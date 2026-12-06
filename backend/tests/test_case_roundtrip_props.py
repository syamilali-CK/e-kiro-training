"""Property test for the case round trip.

# Feature: login-and-registration, Property 11: Case round trip

**Validates: Requirements 9.9, 10.9**

For any valid payload, storing a case and reading it back by id returns the same
full name, IC number, date of death, state and relationship, and the heirs in the
same order with the same names and relationships. Each example runs in its own
transaction that is rolled back afterwards. All data is fictional.
"""

from datetime import date

from hypothesis import HealthCheck, given, settings, strategies as st
from sqlalchemy.orm import Session

from app.models import User
from app.schemas.case import (
    NAME_MAX_LENGTH,
    RELATIONSHIP_CODES,
    STATE_CODES,
    CaseCreate,
    DeceasedIn,
    HeirIn,
)
from app.services import case_service
from app.services.security import hash_password

TODAY = date(2030, 1, 1)

# 1 to 200 characters, no NUL (PostgreSQL text) and no surrogates.
names = st.text(
    alphabet=st.characters(blacklist_categories=("Cs",), blacklist_characters="\x00"),
    min_size=1,
    max_size=NAME_MAX_LENGTH,
)
ic_numbers = st.from_regex(r"[0-9]{6}-[0-9]{2}-[0-9]{4}", fullmatch=True, alphabet="0123456789-")
dates_of_death = st.dates(min_value=date(1900, 1, 1), max_value=TODAY)
heirs = st.lists(
    st.builds(HeirIn, name=names, relationship=st.sampled_from(RELATIONSHIP_CODES)),
    min_size=1,
    max_size=8,
)
payloads = st.builds(
    CaseCreate,
    submit=st.booleans(),
    deceased=st.builds(
        DeceasedIn,
        full_name=names,
        ic_number=ic_numbers,
        date_of_death=dates_of_death,
        state=st.sampled_from(STATE_CODES),
    ),
    applicant_relationship=st.sampled_from(RELATIONSHIP_CODES),
    heirs=heirs,
)


@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(payload=payloads)
def test_saved_case_reads_back_unchanged(engine, payload):
    # Per-example rollback: commits become savepoints, the outer transaction is rolled back.
    connection = engine.connect()
    outer = connection.begin()
    db_session = Session(
        bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
    )
    try:
        user = User(
            email="roundtrip@example.test",
            name="Fictional Person",
            password_hash=hash_password("Fictional-Pass-123"),
            role="applicant",
            is_active=True,
            failed_login_count=0,
            locked_until=None,
        )
        db_session.add(user)
        db_session.commit()

        saved = case_service.create_case(db_session, user, payload, today=TODAY)
        case_id = saved.id

        # Force a real read from the database, not the identity map.
        db_session.expire_all()
        detail = case_service.to_detail(case_service.get_own_case(db_session, user, case_id))

        assert detail.deceased.full_name == payload.deceased.full_name
        assert detail.deceased.ic_number == payload.deceased.ic_number
        assert detail.deceased.date_of_death == payload.deceased.date_of_death
        assert detail.deceased.state == payload.deceased.state
        assert detail.applicant_relationship == payload.applicant_relationship
        assert [(h.name, h.relationship) for h in detail.heirs] == [
            (h.name, h.relationship) for h in payload.heirs
        ]
    finally:
        db_session.close()
        outer.rollback()
        connection.close()
