"""Applicant case endpoints (Design: HTTP API). Applicant only."""

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.deps import get_db, require_role
from app.models import User
from app.schemas.case import CaseCreate, CaseDetail, CaseSummary
from app.schemas.errors import MessageResponse, ValidationErrorResponse
from app.services import case_service

router = APIRouter(prefix="/api/cases", tags=["cases"])

NOT_FOUND_MESSAGE = "Case not found"


@router.post(
    "",
    status_code=201,
    response_model=CaseDetail,
    responses={422: {"model": ValidationErrorResponse}},
)
def create_case(
    payload: CaseCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("applicant")),
):
    try:
        case = case_service.create_case(db, user, payload)
    except case_service.CaseValidationError as exc:
        return JSONResponse(
            status_code=422,
            content={"errors": [e.model_dump() for e in exc.errors]},
        )
    return case_service.to_detail(case)


@router.get("", response_model=list[CaseSummary])
def list_cases(
    db: Session = Depends(get_db),
    user: User = Depends(require_role("applicant")),
):
    return [case_service.to_summary(c) for c in case_service.list_own_cases(db, user)]


@router.get(
    "/{case_id}",
    response_model=CaseDetail,
    responses={404: {"model": MessageResponse}},
)
def get_case(
    case_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("applicant")),
):
    try:
        case = case_service.get_own_case(db, user, case_id)
    except case_service.CaseNotFound:
        return JSONResponse(status_code=404, content={"message": NOT_FOUND_MESSAGE})
    return case_service.to_detail(case)
