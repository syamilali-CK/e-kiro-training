"""Case request and response models and the fixed value lists (Design: HTTP API).

The request models are lenient on purpose (optional fields, no length limits).
Field rules live in ``services/case_validation.py`` so that one function returns
one error per invalid field for drafts and submissions alike.
"""

from datetime import date, datetime

from pydantic import BaseModel, Field

RELATIONSHIP_CODES: tuple[str, ...] = (
    "spouse",
    "son",
    "daughter",
    "father",
    "mother",
    "brother",
    "sister",
    "grandson",
    "granddaughter",
    "grandfather",
    "grandmother",
    "other",
)

STATE_CODES: tuple[str, ...] = (
    "johor",
    "kedah",
    "kelantan",
    "melaka",
    "negeri_sembilan",
    "pahang",
    "perak",
    "perlis",
    "pulau_pinang",
    "sabah",
    "sarawak",
    "selangor",
    "terengganu",
    "kuala_lumpur",
    "labuan",
    "putrajaya",
)

STATUS_DRAFT = "draft"
STATUS_SUBMITTED = "submitted_awaiting_documents"
STATUS_CODES: tuple[str, ...] = (STATUS_DRAFT, STATUS_SUBMITTED)
STATUS_LABELS: dict[str, str] = {
    STATUS_DRAFT: "Draft",
    STATUS_SUBMITTED: "Submitted - awaiting documents",
}

NAME_MAX_LENGTH = 200
MAX_HEIRS = 30


class DeceasedIn(BaseModel):
    full_name: str | None = None
    ic_number: str | None = None
    date_of_death: date | None = None
    state: str | None = None


class HeirIn(BaseModel):
    name: str | None = None
    relationship: str | None = None


class CaseCreate(BaseModel):
    submit: bool = False
    deceased: DeceasedIn = Field(default_factory=DeceasedIn)
    applicant_relationship: str | None = None
    heirs: list[HeirIn] | None = None


class DeceasedOut(BaseModel):
    full_name: str
    ic_number: str
    date_of_death: date
    state: str


class HeirOut(BaseModel):
    name: str
    relationship: str


class CaseDetail(BaseModel):
    """Full case, returned only to the owner (includes the full IC number)."""

    id: str
    status: str
    status_label: str
    reference_number: str | None
    deceased: DeceasedOut
    applicant_relationship: str
    heirs: list[HeirOut]
    created_at: datetime
    submitted_at: datetime | None


class CaseSummary(BaseModel):
    """List row. Carries the masked IC number only (Req 13.7)."""

    id: str
    status: str
    status_label: str
    reference_number: str | None
    deceased_full_name: str
    deceased_ic_masked: str
    created_at: datetime
    submitted_at: datetime | None
