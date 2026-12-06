"""Officer work queue (Design: HTTP API). Read-only; no status controls."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.deps import get_db, require_role
from app.models import User
from app.schemas.case import CaseSummary
from app.services import case_service

router = APIRouter(prefix="/api/work-queue", tags=["work-queue"])


@router.get("", response_model=list[CaseSummary])
def work_queue(
    db: Session = Depends(get_db),
    _user: User = Depends(require_role("officer")),
):
    return [case_service.to_summary(c) for c in case_service.officer_queue(db)]
