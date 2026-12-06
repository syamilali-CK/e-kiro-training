"""Officer work queue (Design: HTTP API). Read-only; no status controls."""

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.deps import get_db, require_role
from app.models import User
from app.schemas.case import CaseSummary
from app.schemas.document import ReviewCaseOut
from app.schemas.errors import MessageResponse
from app.services import case_service, document_service

router = APIRouter(prefix="/api/work-queue", tags=["work-queue"])


@router.get("", response_model=list[CaseSummary])
def work_queue(
    db: Session = Depends(get_db),
    _user: User = Depends(require_role("officer")),
):
    return [case_service.to_summary(c) for c in case_service.officer_queue(db)]


@router.get(
    "/{case_id}",
    response_model=ReviewCaseOut,
    responses={404: {"model": MessageResponse}},
)
def review_case(
    case_id: str,
    db: Session = Depends(get_db),
    _user: User = Depends(require_role("officer")),
):
    """Read-only officer view. A missing and a Draft case give the same 404."""
    try:
        return document_service.review_case(db, case_id)
    except document_service.CaseNotFound:
        return JSONResponse(status_code=404, content={"message": "Case not found"})
