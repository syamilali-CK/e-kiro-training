"""Document upload and review (Req 1.3, 1.4, 1.6, 2.9, 3.3, 3.4, 5.1, 5.4, 6.1,
9.2-9.5, 9.7, 10.1, 10.2).

Order of checks: owner (404), draft (409), limit (409), document type (422),
file (413/415/422), extraction, checks. Nothing is written until all pass. The
file is written first, then the rows are committed; if the database write
fails the file is removed. No function here sets a Case_Status. No share
calculation.

Logs carry ids and counts only, never values, source text, names or IC numbers.
"""

import logging
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, BinaryIO

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Case, Document, DocumentFlag, ExtractedField, User
from app.schemas.case import STATUS_DRAFT, STATUS_SUBMITTED
from app.schemas.document import (
    DOCUMENT_TYPES,
    DocumentOut,
    ExtractedFieldOut,
    FlagOut,
    ReviewCaseOut,
    field_label,
    missing_fields,
)
from app.services import case_service, mock_extractor
from app.services.document_checks import run_checks
from app.services.upload_validation import (
    MAX_FILE_SIZE,
    extension_of,
    read_limited,
    validate_upload,
)

logger = logging.getLogger(__name__)

MAX_DOCUMENTS_PER_CASE = 20
MAX_DISPLAY_NAME_LENGTH = 255

MSG_DRAFT = "Submit the case before uploading documents."
MSG_LIMIT = f"This case already has the maximum of {MAX_DOCUMENTS_PER_CASE} documents."
MSG_DOCUMENT_TYPE = "Choose a document type."

CONTENT_TYPES: dict[str, str] = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".txt": "text/plain",
}


class DocumentUploadError(Exception):
    """Upload rejected. Nothing was stored. ``field`` feeds the shared error shape."""

    def __init__(self, status: int, field: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.field = field
        self.message = message


# Re-exported so the API layer handles one family of errors from this module.
CaseNotFound = case_service.CaseNotFound
ExtractionConfigError = mock_extractor.ExtractionConfigError


def display_file_name(raw: str | None) -> str:
    """Client file name as display text: path part removed, at most 255 characters."""
    name = (raw or "").replace("\\", "/").rsplit("/", 1)[-1].strip()
    return name[:MAX_DISPLAY_NAME_LENGTH]


def content_type_for(file_name: str) -> str:
    """Content type derived from the extension, never from the client."""
    return CONTENT_TYPES.get(extension_of(file_name), "application/octet-stream")


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _document_count(db: Session, case_id: uuid.UUID) -> int:
    return db.scalar(
        select(func.count()).select_from(Document).where(Document.case_id == case_id)
    ) or 0


def _to_out(
    document: Document,
    fields: list[ExtractedField],
    flags: list[DocumentFlag],
) -> DocumentOut:
    ordered_fields = sorted(fields, key=lambda f: f.position)
    ordered_flags = sorted(flags, key=lambda f: f.position)
    return DocumentOut(
        id=str(document.id),
        document_type=document.document_type,
        file_name=document.file_name,
        size_bytes=document.size_bytes,
        uploaded_at=document.uploaded_at,
        fields=[
            ExtractedFieldOut(
                field_name=f.field_name,
                label=field_label(f.field_name),
                value=f.value,
                source_text=f.source_text,
                confidence=f.confidence,
            )
            for f in ordered_fields
        ],
        missing_fields=missing_fields(document.document_type, ordered_fields),
        flags=[
            FlagOut(field_name=f.field_name, code=f.code, message=f.message)
            for f in ordered_flags
        ],
    )


def _load_documents(db: Session, case_id: uuid.UUID) -> list[DocumentOut]:
    documents = list(
        db.scalars(
            select(Document)
            .where(Document.case_id == case_id)
            .order_by(Document.uploaded_at.asc(), Document.id.asc())
        )
    )
    if not documents:
        return []
    ids = [d.id for d in documents]
    fields: dict[uuid.UUID, list[ExtractedField]] = {i: [] for i in ids}
    flags: dict[uuid.UUID, list[DocumentFlag]] = {i: [] for i in ids}
    for f in db.scalars(select(ExtractedField).where(ExtractedField.document_id.in_(ids))):
        fields[f.document_id].append(f)
    for g in db.scalars(select(DocumentFlag).where(DocumentFlag.document_id.in_(ids))):
        flags[g.document_id].append(g)
    return [_to_out(d, fields[d.id], flags[d.id]) for d in documents]


def list_documents(db: Session, applicant: User, case_id: Any) -> list[DocumentOut]:
    """Documents of an owned case, oldest first. ``CaseNotFound`` otherwise."""
    case = case_service.get_own_case(db, applicant, case_id)
    return _load_documents(db, case.id)


def upload_document(
    db: Session,
    applicant: User,
    case_id: Any,
    *,
    document_type: str | None,
    file_name: str | None,
    stream: BinaryIO,
    upload_dir: str | os.PathLike[str] | None = None,
) -> DocumentOut:
    """Validate, extract, check and store one document.

    Raises ``CaseNotFound``, ``DocumentUploadError`` (nothing stored),
    ``ExtractionConfigError`` (nothing stored) or lets a database or disk error
    propagate after removing the written file.
    """
    case = case_service.get_own_case(db, applicant, case_id)
    if case.status == STATUS_DRAFT:
        raise DocumentUploadError(409, "case", MSG_DRAFT)
    if _document_count(db, case.id) >= MAX_DOCUMENTS_PER_CASE:
        raise DocumentUploadError(409, "case", MSG_LIMIT)
    if document_type not in DOCUMENT_TYPES:
        raise DocumentUploadError(422, "document_type", MSG_DOCUMENT_TYPE)

    name = display_file_name(file_name)
    data = read_limited(stream, MAX_FILE_SIZE)
    problem = validate_upload(name, data)
    if problem is not None:
        raise DocumentUploadError(problem.status, "file", problem.message)

    extracted = mock_extractor.extract(name)
    flags = run_checks(
        document_type, extracted, case.deceased_full_name, case.deceased_ic_number
    )

    storage_key = str(uuid.uuid4())
    directory = Path(upload_dir if upload_dir is not None else get_settings().upload_dir)
    path = directory / storage_key
    try:
        directory.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        document = Document(
            case_id=case.id,
            uploaded_by=applicant.id,
            document_type=document_type,
            file_name=name,
            content_type=content_type_for(name),
            size_bytes=len(data),
            storage_key=storage_key,
            uploaded_at=_utc_now(),
        )
        db.add(document)
        db.flush()
        field_rows = [
            ExtractedField(
                document_id=document.id,
                position=i,
                field_name=f.field_name,
                value=f.value,
                source_text=f.source_text,
                confidence=f.confidence,
            )
            for i, f in enumerate(extracted)
        ]
        flag_rows = [
            DocumentFlag(
                document_id=document.id,
                position=i,
                field_name=f.field_name,
                code=f.code,
                message=f.message,
            )
            for i, f in enumerate(flags)
        ]
        db.add_all(field_rows + flag_rows)
        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        path.unlink(missing_ok=True)
        logger.error("document upload failed case_id=%s", case.id)
        raise

    logger.info(
        "document stored id=%s case_id=%s fields=%d flags=%d",
        document.id, case.id, len(field_rows), len(flag_rows),
    )
    return _to_out(document, field_rows, flag_rows)


def review_case(db: Session, case_id: Any) -> ReviewCaseOut:
    """Officer view of a submitted case. Missing and draft cases both raise ``CaseNotFound``."""
    try:
        parsed = case_id if isinstance(case_id, uuid.UUID) else uuid.UUID(str(case_id))
    except ValueError:
        raise CaseNotFound() from None
    case = db.scalars(
        select(Case).where(Case.id == parsed, Case.status == STATUS_SUBMITTED)
    ).first()
    if case is None:
        raise CaseNotFound()
    return ReviewCaseOut(
        case_id=str(case.id),
        reference_number=case.reference_number,
        status=case.status,
        deceased_full_name=case.deceased_full_name,
        deceased_ic_number=case.deceased_ic_number,
        documents=_load_documents(db, case.id),
    )
