"""Case storage and queries (Req 9.8, 9.9, 10.7-10.9, 11.x, 12.x, 13.2, 13.3, 14.1, 14.2, 16.4).

Only two statuses exist here: draft and submitted_awaiting_documents. No
function sets any other status. No AI extraction and no share calculation.
"""

import uuid
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Case, DeclaredHeir, User
from app.schemas.case import (
    STATUS_DRAFT,
    STATUS_LABELS,
    STATUS_SUBMITTED,
    CaseCreate,
    CaseDetail,
    CaseSummary,
    DeceasedOut,
    HeirOut,
)
from app.schemas.errors import FieldError
from app.services.case_validation import today_in_kuala_lumpur, validate_case_payload
from app.services.masking import mask_ic_number
from app.services.reference_number import next_reference


class CaseValidationError(Exception):
    """Payload invalid. Nothing was stored."""

    def __init__(self, errors: list[FieldError]) -> None:
        super().__init__("invalid case payload")
        self.errors = errors


class CaseNotFound(Exception):
    """Missing case, or one owned by another Applicant (same outcome, Req 13.3)."""


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def to_detail(case: Case) -> CaseDetail:
    return CaseDetail(
        id=str(case.id),
        status=case.status,
        status_label=STATUS_LABELS[case.status],
        reference_number=case.reference_number,
        deceased=DeceasedOut(
            full_name=case.deceased_full_name,
            ic_number=case.deceased_ic_number,
            date_of_death=case.date_of_death,
            state=case.state_of_residence,
        ),
        applicant_relationship=case.applicant_relationship,
        heirs=[HeirOut(name=h.name, relationship=h.relationship) for h in case.heirs],
        created_at=case.created_at,
        submitted_at=case.submitted_at,
    )


def to_summary(case: Case) -> CaseSummary:
    return CaseSummary(
        id=str(case.id),
        status=case.status,
        status_label=STATUS_LABELS[case.status],
        reference_number=case.reference_number,
        deceased_full_name=case.deceased_full_name,
        deceased_ic_masked=mask_ic_number(case.deceased_ic_number),
        created_at=case.created_at,
        submitted_at=case.submitted_at,
    )


def create_case(
    db: Session,
    applicant: User,
    payload: CaseCreate,
    *,
    today: date | None = None,
    now: datetime | None = None,
) -> Case:
    """Store a draft or a submission. Commits on success, rolls back on any failure.

    Raises ``CaseValidationError`` (nothing stored, no reference number used) or
    lets a ``SQLAlchemyError`` propagate after rolling back.
    """
    errors = validate_case_payload(
        payload, today if today is not None else today_in_kuala_lumpur()
    )
    if errors:
        raise CaseValidationError(errors)

    moment = (now if now is not None else _utc_now()).astimezone(timezone.utc)
    deceased = payload.deceased
    try:
        case = Case(
            applicant_id=applicant.id,
            status=STATUS_SUBMITTED if payload.submit else STATUS_DRAFT,
            deceased_full_name=deceased.full_name,
            deceased_ic_number=deceased.ic_number,
            date_of_death=deceased.date_of_death,
            state_of_residence=deceased.state,
            applicant_relationship=payload.applicant_relationship,
            created_at=moment,
        )
        case.heirs = [
            DeclaredHeir(position=i, name=h.name, relationship=h.relationship)
            for i, h in enumerate(payload.heirs or [])
        ]
        if payload.submit:
            case.submitted_at = moment
            case.reference_number = next_reference(db, moment.year)
        db.add(case)
        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise
    return case


def list_own_cases(db: Session, applicant: User) -> list[Case]:
    """Own cases, newest first."""
    stmt = (
        select(Case)
        .where(Case.applicant_id == applicant.id)
        .order_by(Case.created_at.desc(), Case.id.desc())
    )
    return list(db.scalars(stmt))


def get_own_case(db: Session, applicant: User, case_id: Any) -> Case:
    """Own case with heirs, or ``CaseNotFound`` for missing or foreign cases."""
    try:
        parsed = case_id if isinstance(case_id, uuid.UUID) else uuid.UUID(str(case_id))
    except ValueError:
        raise CaseNotFound() from None
    stmt = (
        select(Case)
        .options(selectinload(Case.heirs))
        .where(Case.id == parsed, Case.applicant_id == applicant.id)
    )
    case = db.scalars(stmt).first()
    if case is None:
        raise CaseNotFound()
    return case


def officer_queue(db: Session) -> list[Case]:
    """Submitted cases, oldest submission first."""
    stmt = (
        select(Case)
        .where(Case.status == STATUS_SUBMITTED)
        .order_by(Case.submitted_at.asc(), Case.id.asc())
    )
    return list(db.scalars(stmt))
