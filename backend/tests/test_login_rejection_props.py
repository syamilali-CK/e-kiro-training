"""Property test for identical rejection of failed logins.

Feature: login-and-registration, Property 2: Identical rejection for unknown email and wrong password

**Validates: Requirements 2.2, 2.3, 2.4**

Unknown email, inactive user and wrong password for an existing unlocked user
must all return the same status code and body (401, "Invalid email or password").
Each example runs in its own transaction that is rolled back afterwards.
All data is fictional.
"""

from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient
from hypothesis import HealthCheck, given, settings, strategies as st
from sqlalchemy.orm import Session

from app.deps import get_db
from app.main import app
from app.models import User
from app.services.security import hash_password

EXPECTED_STATUS = 401
EXPECTED_BODY = {"message": "Invalid email or password"}
REAL_PASSWORD = "Fictional-Pass-123"

local_parts = st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789._-", min_size=1, max_size=20)
emails = local_parts.map(lambda part: f"{part}@example.test")
# Non-empty (Req 1.3), no NUL (PostgreSQL text and HTTP form), differs from the real password.
passwords = st.text(
    alphabet=st.characters(blacklist_categories=("Cs",), blacklist_characters="\x00"),
    min_size=1,
    max_size=40,
).filter(lambda value: value != REAL_PASSWORD)

scenarios = st.sampled_from(["unknown", "inactive", "wrong_password"])


@pytest.fixture
def client_factory(engine):
    @contextmanager
    def make() -> Iterator[tuple[TestClient, Session]]:
        connection = engine.connect()
        outer = connection.begin()
        session = Session(
            bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
        )
        app.dependency_overrides[get_db] = lambda: (yield session)
        try:
            yield TestClient(app), session
        finally:
            app.dependency_overrides.pop(get_db, None)
            session.close()
            outer.rollback()
            connection.close()

    return make


def _add_user(session: Session, email: str, *, is_active: bool) -> None:
    session.add(
        User(
            email=email,
            name="Fictional Person",
            password_hash=hash_password(REAL_PASSWORD),
            role="applicant",
            is_active=is_active,
            failed_login_count=0,
            locked_until=None,
        )
    )
    session.commit()


# The fixture only builds a factory; each example opens and rolls back its own transaction.
@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(scenario=scenarios, email=emails, password=passwords)
def test_failed_logins_get_identical_response(client_factory, scenario, email, password):
    with client_factory() as (client, session):
        if scenario == "inactive":
            _add_user(session, email, is_active=False)
            attempt_password = REAL_PASSWORD  # even the right password is rejected (Req 2.3)
        elif scenario == "wrong_password":
            _add_user(session, email, is_active=True)
            attempt_password = password
        else:
            attempt_password = password

        response = client.post(
            "/api/auth/login", json={"email": email, "password": attempt_password}
        )

        assert response.status_code == EXPECTED_STATUS
        assert response.json() == EXPECTED_BODY
        assert "set-cookie" not in response.headers
