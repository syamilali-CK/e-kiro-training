"""Document response models and fixed value lists (Design: HTTP API).

Responses only. The upload request carries a file and a document type, never
extracted values, source text, confidence or flags (Req 7.4).
"""

from collections.abc import Iterable
from datetime import datetime
from typing import Any

from pydantic import BaseModel

from app.services.document_checks import FIELD_LABELS, FIELD_ORDER, REQUIRED

DOCUMENT_TYPES: tuple[str, ...] = ("death_certificate", "ic_copy", "other")
DOCUMENT_TYPE_LABELS: dict[str, str] = {
    "death_certificate": "Death certificate",
    "ic_copy": "IC copy",
    "other": "Other",
}
FIELD_NAMES: tuple[str, ...] = FIELD_ORDER
CONFIDENCE_LABELS: dict[str, str] = {"high": "High", "medium": "Medium", "low": "Low"}
FLAG_CODES: tuple[str, ...] = ("missing", "uncertain", "mismatch")
FLAG_CODE_LABELS: dict[str, str] = {
    "missing": "Missing",
    "uncertain": "Uncertain",
    "mismatch": "Mismatch",
}


class ExtractedFieldOut(BaseModel):
    field_name: str
    label: str
    value: str
    source_text: str
    confidence: str


class FlagOut(BaseModel):
    field_name: str
    code: str
    message: str


class DocumentOut(BaseModel):
    id: str
    document_type: str
    file_name: str
    size_bytes: int
    uploaded_at: datetime
    fields: list[ExtractedFieldOut]
    missing_fields: list[str]
    flags: list[FlagOut]


class ReviewCaseOut(BaseModel):
    """Officer view of a submitted case. Includes the registered IC number."""

    case_id: str
    reference_number: str | None
    status: str
    deceased_full_name: str
    deceased_ic_number: str
    documents: list[DocumentOut]


def missing_fields(document_type: str, fields: Iterable[Any]) -> list[str]:
    """Required fields of the type that have no usable value (Req 5.5)."""
    present = {
        getattr(f, "field_name", None)
        for f in fields
        if isinstance(getattr(f, "value", None), str) and f.value.strip()
    }
    return [n for n in REQUIRED.get(document_type, ()) if n not in present]


def field_label(field_name: str) -> str:
    return FIELD_LABELS.get(field_name, field_name)
