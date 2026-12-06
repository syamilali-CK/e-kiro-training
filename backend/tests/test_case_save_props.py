"""Property test for the outcome of saving a case.

Feature: login-and-registration, Property 12: Save outcome by action

**Validates: Requirements 11.1, 11.3, 12.1, 12.4, 12.6, 12.8**

Valid payload with submit=false stores exactly one draft (no reference number,
no submitted_at, owned by the creating Applicant, UTC created_at). Valid payload
with submit=true stores one submitted_awaiting_documents case with a reference
number and a UTC submitted_at. An invalid payload stores nothing and consumes no
reference number. The status is always one of the two allowed values.
Each example runs in its own transaction that is rolled back afterwards.
All data is fictional.
"""

import re
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, timedelta, timezone

import pytest
from hypothesis import HealthCheck, given, settings, strategies as st
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Case, DeclaredHeir, ReferenceCounter, User
from app.schemas.case import (
    MAX_HEIRS,
    RELATIONSHIP_CODES,
    STATE_CODES,
    STATUS_CODES,
    STATUS_DRAFT,
    STATUS_SUBMITTED,
    CaseCreate,
    DeceasedIn,
    HeirIn,
)
from app.services import case_service
from app.services.case_validation import today_in_kuala_lumpur

REFERENCE_RE = re.compile(r"EF-\d{4}-\d{4,}")

names = st.text(
    alphabet=st.characters(blacklist_categories=("Cs",), blacklist_characters="\x00"),
    min_size=1,
    max_size=50,
)
ic_numbers = st.from_regex(r"[0-9]{6}-[0-9]{2}-[0-9]{4}", fullmatch=True)
dates_of_death = st.dates(min_value=date(1950, 1, 1), max_value=date(2100, 1, 1)).filter(
    lambda d: d <= today_in_kuala_lumpur()
)
heirs = st.builds(
    HeirIn, name=names, relationship=st.sampled_from(RELATIONSHIP_CODES)
)


@st.composite
def valid_payloads(draw, submit: bool) -> CaseCreate:
    return CaseCreate(
        submit=submit,
        deceased=DeceasedIn(
            full_name=draw(names),
            ic_number=draw(ic_numbers),
            date_of_death=draw(dates_of_death),
            state=draw(st.sampled_from(STATE_CODES)),
        ),
        applicant_relationship=draw(st.sampled_from(RELATIONSHIP_CODES)),
        heirs=draw(st.lists(heirs, min_size=1, max_size=5)),
    )


@st.composite
def invalid_payloads(draw) -> CaseCreate:
    """A valid payload with one field broken."""
    payload = draw(valid_payloads(submit=draw(st.booleans())))
    breakage = draw(
        st.sampled_from(
            [
                "name",
                "ic",
                "future_date",
                "state",
                "relationship",
                "no_heirs",
                "too_many_heirs",
                "heir_name",
                "heir_relationship",
            ]
        )
    )
    if breakage == "name":
        payload.deceased.full_name = draw(st.sampled_from(["", None, "x" * 201]))
    elif breakage == "ic":
        payload.deceased.ic_number = draw(
            st.sampled_from(["", None, "123456-12-123", "12345612-1234", "abcdef-12-1234"])
        )
    elif breakage == "future_date":
        payload.deceased.date_of_death = today_in_kuala_lumpur() + timedelta(
            days=draw(st.integers(min_value=2, max_value=3000))
        )
    elif breakage == "state":
        payload.deceased.state = draw(st.sampled_from(["", None, "atlantis"]))
    elif breakage == "relationship":
        payload.applicant_relationship = draw(st.sampled_from(["", None, "cousin"]))
    elif breakage == "no_heirs":
        payload.heirs = draw(st.sampled_from([None, []]))
    elif breakage == "too_many_heirs":
        payload.heirs = [HeirIn(name="Fictional Heir", relationship="son")] * (MAX_HEIRS + 1)
    elif breakage == "heir_name":
        payload.heirs[0].name = draw(st.sampled_from(["", None]))
    else:
        payload.heirs[0].relationship = draw(st.sampled_from(["", None, "cousin"]))
    return payload


@pytest.fixture
def session_factory(engine):
    @contextmanager
    def make() -> Iterator[tuple[Session, User]]:
        connection = engine.connect()
        outer = connection.begin()
        session = Session(
            bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
        )
        try:
            applicant = User(
                email="applicant.props@example.test",
                name="Fictional Applicant",
                password_hash="not-a-real-hash",
                role="applicant",
                is_active=True,
                failed_login_count=0,
                locked_until=None,
            )
            session.add(applicant)
            session.commit()
            yield session, applicant
        finally:
            session.close()
            outer.rollback()
            connection.close()

    return make


def _case_count(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(Case))


def _heir_count(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(DeclaredHeir))


def _counter_state(session: Session) -> list[tuple[int, int]]:
    rows = session.execute(
        select(ReferenceCounter.year, ReferenceCounter.last_value).order_by(
            ReferenceCounter.year
        )
    )
    return [(r.year, r.last_value) for r in rows]


SETTINGS = settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)


@SETTINGS
@given(payload=valid_payloads(submit=False))
def test_valid_draft_is_stored_as_draft(session_factory, payload):
    with session_factory() as (session, applicant):
        before = _case_count(session)
        case = case_service.create_case(session, applicant, payload)

        assert _case_count(session) == before + 1
        assert case.status == STATUS_DRAFT
        assert case.reference_number is None
        assert case.submitted_at is None
        assert case.applicant_id == applicant.id
        assert case.created_at.utcoffset() == timedelta(0)
        assert case.created_at.tzinfo is not None
        assert case.status in STATUS_CODES


@SETTINGS
@given(payload=valid_payloads(submit=True))
def test_valid_submission_gets_reference_and_status(session_factory, payload):
    with session_factory() as (session, applicant):
        before = _case_count(session)
        case = case_service.create_case(session, applicant, payload)

        assert _case_count(session) == before + 1
        assert case.status == STATUS_SUBMITTED
        assert case.reference_number is not None
        assert REFERENCE_RE.fullmatch(case.reference_number)
        assert case.submitted_at is not None
        assert case.submitted_at.utcoffset() == timedelta(0)
        assert case.submitted_at.astimezone(timezone.utc) == case.submitted_at
        assert case.applicant_id == applicant.id
        assert case.status in STATUS_CODES


@SETTINGS
@given(payload=invalid_payloads())
def test_invalid_payload_stores_nothing_and_uses_no_reference(session_factory, payload):
    with session_factory() as (session, applicant):
        cases_before = _case_count(session)
        heirs_before = _heir_count(session)
        counters_before = _counter_state(session)

        with pytest.raises(case_service.CaseValidationError):
            case_service.create_case(session, applicant, payload)

        assert _case_count(session) == cases_before
        assert _heir_count(session) == heirs_before
        assert _counter_state(session) == counters_before
