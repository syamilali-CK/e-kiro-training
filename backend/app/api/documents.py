"""Applicant document endpoints (Design: HTTP API).

Upload and list only. No endpoint edits, deletes or serves a Document
(Req 7.2, 10.4); PUT, PATCH and DELETE answer 405 (Req 7.3). The upload reads
only the ``file`` and ``document_type`` parts, so a client cannot send extracted
values or flags (Req 7.4).
"""

import io

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.deps import get_db, require_role
from app.models import User
from app.schemas.document import DocumentOut
from app.schemas.errors import MessageResponse, ValidationErrorResponse
from app.services import document_service

router = APIRouter(prefix="/api/cases/{case_id}/documents", tags=["documents"])

NOT_FOUND_MESSAGE = "Case not found"
GENERIC_ERROR_MESSAGE = "Something went wrong. Try again later."
METHOD_NOT_ALLOWED_MESSAGE = "Method not allowed"


@router.post(
    "",
    status_code=201,
    response_model=DocumentOut,
    responses={
        404: {"model": MessageResponse},
        409: {"model": ValidationErrorResponse},
        413: {"model": ValidationErrorResponse},
        415: {"model": ValidationErrorResponse},
        422: {"model": ValidationErrorResponse},
    },
)
def upload_document(
    case_id: str,
    document_type: str | None = Form(default=None),
    file: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(require_role("applicant")),
):
    stream = file.file if file is not None else io.BytesIO(b"")
    file_name = file.filename if file is not None else None
    try:
        document = document_service.upload_document(
            db,
            user,
            case_id,
            document_type=document_type,
            file_name=file_name,
            stream=stream,
        )
    except document_service.CaseNotFound:
        return JSONResponse(status_code=404, content={"message": NOT_FOUND_MESSAGE})
    except document_service.DocumentUploadError as exc:
        return JSONResponse(
            status_code=exc.status,
            content={"errors": [{"field": exc.field, "message": exc.message}]},
        )
    except OSError:
        # Disk failure: the service already removed any written file.
        return JSONResponse(status_code=500, content={"message": GENERIC_ERROR_MESSAGE})
    return document


@router.get(
    "",
    response_model=list[DocumentOut],
    responses={404: {"model": MessageResponse}},
)
def list_documents(
    case_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("applicant")),
):
    try:
        return document_service.list_documents(db, user, case_id)
    except document_service.CaseNotFound:
        return JSONResponse(status_code=404, content={"message": NOT_FOUND_MESSAGE})


def _method_not_allowed(allow: str) -> JSONResponse:
    return JSONResponse(
        status_code=405,
        content={"message": METHOD_NOT_ALLOWED_MESSAGE},
        headers={"Allow": allow},
    )


@router.api_route(
    "",
    methods=["PUT", "PATCH", "DELETE"],
    include_in_schema=False,
)
def collection_method_not_allowed(case_id: str):
    return _method_not_allowed("GET, POST")


@router.api_route(
    "/{document_id}",
    methods=["PUT", "PATCH", "DELETE"],
    include_in_schema=False,
)
def document_method_not_allowed(case_id: str, document_id: str):
    return _method_not_allowed("")
