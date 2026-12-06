"""Property test for case visibility.

Feature: login-and-registration, Property 14: Case visibility

**Validates: Requirements 13.2, 13.3, 14.1, 14.2**

For any mix of applicants, drafts and submissions:
- listing as applicant A returns exactly A's cases;
- fetching another applicant's case returns 404;
- the officer queue returns exactly the submitted cases and no drafts.
Each example runs in its own transaction that is rolled back afterwards.
All data is fictional.
"""

import itertools
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from hypothesis import HealthCheck, given, settings, strategies as st
from sqlalchemy.orm import Session

from app.deps import get_db
from app.main import app
from app.models import Case, User
from app.schemas.case import STATUS_DRAFT, STATUS_SUBMITTED
from app.services import session_service

_counter = itertools.count(1)
_BASE_TIME = datetime(2025, 1, 1, tzinfo=timezone.utc)

# Each case: (owner index, is_submitted). Up to 3 applicants, up to 8 cases.
case_specs = st.lists(
    st.tuples(st.integers(min_value=0, max_value=2), st.booleans()), max_size=8
)


@pytest.fixture
def client_factory(engine):
    @contextmanager
    def make() -> Iterator[tuple[Session, "callable"]]:
        connection = engine.connect()
        outer = connection.begin()
        session = Session(
            bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
        )
        app.dependency_overrides[get_db] = lambda: (yield session)

        def client_for(user: User) -> TestClient:
            client = TestClient(app)
            client.cookies.set(session_service.COOKIE_NAME, session_service.create_session(session, user))
            return client

        try:
            yield session, client_for
        finally:
            app.dependency_overrides.pop(get_db, None)
            session.close()
            outer.rollback()
            connection.close()

    return make


def _add_user(session: Session, email: str, role: str) -> User:
    user = User(
        email=email,
        name="Fictional Person",
        password_hash="not-a-real-hash",
        role=role,
        is_active=True,
        failed_login_count=0,
        locked_until=None,
    )
    session.add(user)
    session.flush()
    return user


def _add_case(session: Session, owner: User, submitted: bool) -> Case:
    n = next(_counter)
    moment = _BASE_TIME + timedelta(minutes=n)
    case = Case(
        applicant_id=owner.id,
        status=STATUS_SUBMITTED if submitted else STATUS_DRAFT,
        reference_number=f"EF-TEST-{n:08d}" if submitted else None,
        deceased_full_name="Fictional Deceased",
        deceased_ic_number="000000-00-0000",
        date_of_death=date(2024, 1, 1),
        state_of_residence="Selangor",
        applicant_relationship="Child",
        created_at=moment,
        submitted_at=moment if submitted else None,
    )
    session.add(case)
    session.flush()
    return case


@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(specs=case_specs)
def test_case_visibility(client_factory, specs):
    with client_factory() as (session, client_for):
        applicants = [_add_user(session, f"applicant{i}@example.test", "applicant") for i in range(3)]
        officer = _add_user(session, "officer@example.test", "officer")
        cases = [(_add_case(session, applicants[i], sub), i, sub) for i, sub in specs]

        for index, applicant in enumerate(applicants):
            client = client_for(applicant)
            own = {str(c.id) for c, i, _ in cases if i == index}
            foreign = [str(c.id) for c, i, _ in cases if i != index]

            listed = client.get("/api/cases")
            assert listed.status_code == 200
            assert {item["id"] for item in listed.json()} == own
            assert len(listed.json()) == len(own)

            for case_id in foreign:
                assert client.get(f"/api/cases/{case_id}").status_code == 404

            for case_id in own:
                assert client.get(f"/api/cases/{case_id}").status_code == 200

        queue = client_for(officer).get("/api/work-queue")
        assert queue.status_code == 200
        submitted = {str(c.id) for c, _, sub in cases if sub}
        assert {item["id"] for item in queue.json()} == submitted
        assert len(queue.json()) == len(submitted)
        assert all(item["status"] == STATUS_SUBMITTED for item in queue.json())
