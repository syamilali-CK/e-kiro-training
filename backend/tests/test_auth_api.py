"""Unit tests for authentication (task 3.11). Fictional data only.

Requirements: 18.1, 2.1-2.3, 3.1, 3.2, 3.4, 5.1, 5.2, 5.6, 6.3-6.5.
"""

import dataclasses
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.api import auth as auth_api
from app.config import get_settings
from app.deps import get_db
from app.main import app
from app.models import User, UserSession
from app.services import auth_service, lockout, session_service
from app.services.security import hash_password

PASSWORD = "Correct-Horse-1!"
APPLICANT_EMAIL = "applicant1@example.test"
OFFICER_EMAIL = "officer1@example.test"
FRONTEND_ORIGIN = get_settings().frontend_origin


def _add_user(db, email, role="applicant") -> User:
    user = User(
        email=email,
        name="Aminah Binti Test",
        password_hash=hash_password(PASSWORD),
        role=role,
    )
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def client(db_session):
    app.dependency_overrides[get_db] = lambda: db_session
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def applicant(db_session) -> User:
    return _add_user(db_session, APPLICANT_EMAIL)


@pytest.fixture
def officer(db_session) -> User:
    return _add_user(db_session, OFFICER_EMAIL, role="officer")


def _login(client, email=APPLICANT_EMAIL, password=PASSWORD, **kwargs):
    return client.post(
        "/api/auth/login", json={"email": email, "password": password}, **kwargs
    )


def _set_cookie_header(response) -> str:
    return response.headers["set-cookie"]


# --- Login (Req 2.1-2.3, 18.1) ---


def test_login_success_returns_name_role_and_cookie(client, applicant):
    response = _login(client)
    assert response.status_code == 200
    assert response.json() == {"name": "Aminah Binti Test", "role": "applicant"}
    assert session_service.COOKIE_NAME in response.cookies


def test_login_email_is_case_insensitive(client, applicant):
    assert _login(client, email="  Applicant1@Example.Test ").status_code == 200


def test_login_wrong_password_and_unknown_email_share_one_response(client, applicant):
    wrong = _login(client, password="Wrong-Password-9!")
    unknown = _login(client, email="nobody@example.test")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json() == {
        "message": auth_service.INVALID_CREDENTIALS_MESSAGE
    }
    assert session_service.COOKIE_NAME not in wrong.cookies


# --- Lockout (Req 3.1, 3.2, 3.4) ---


def test_lockout_after_five_failures(client, applicant):
    for _ in range(4):
        assert _login(client, password="Wrong-Password-9!").status_code == 401
    fifth = _login(client, password="Wrong-Password-9!")
    assert fifth.status_code == 401
    # Even the correct password is refused while locked.
    locked = _login(client)
    assert locked.status_code == 423
    assert locked.json() == {"message": "Account locked. Try again in 15 minutes."}
    assert session_service.COOKIE_NAME not in locked.cookies


def test_lock_ends_with_injected_clock(db_session, applicant):
    t0 = datetime(2025, 1, 1, 12, 0, tzinfo=timezone.utc)
    for _ in range(lockout.MAX_FAILURES):
        with pytest.raises(auth_service.InvalidCredentials):
            auth_service.login(db_session, APPLICANT_EMAIL, "Wrong-Password-9!", now=t0)

    with pytest.raises(auth_service.AccountLocked) as locked:
        auth_service.login(db_session, APPLICANT_EMAIL, PASSWORD, now=t0 + timedelta(minutes=14, seconds=1))
    assert locked.value.minutes == 1

    user, cookie = auth_service.login(
        db_session, APPLICANT_EMAIL, PASSWORD, now=t0 + lockout.LOCK_DURATION
    )
    assert user.email == APPLICANT_EMAIL and cookie
    assert user.locked_until is None and user.failed_login_count == 0


# --- Cookie attributes (Req 5.1, 5.2) ---


def test_cookie_attributes_secure_off(client, applicant):
    header = _set_cookie_header(_login(client)).lower()
    assert f"{session_service.COOKIE_NAME}=" in header
    assert "httponly" in header
    assert "samesite=lax" in header
    assert "max-age=28800" in header
    assert "path=/" in header
    assert "secure" not in header.replace("samesite", "")


def test_cookie_secure_toggle_on(client, applicant, monkeypatch):
    secure = dataclasses.replace(get_settings(), cookie_secure=True)
    monkeypatch.setattr(auth_api, "get_settings", lambda: secure)
    header = _set_cookie_header(_login(client)).lower()
    assert "; secure" in header
    assert "httponly" in header and "samesite=lax" in header


# --- Logout (Req 5.6) ---


def test_logout_clears_cookie_and_deletes_session_row(client, applicant, db_session):
    _login(client)
    assert db_session.query(UserSession).count() == 1

    response = client.post("/api/auth/logout")
    assert response.status_code == 204
    header = _set_cookie_header(response).lower()
    assert f"{session_service.COOKIE_NAME}=" in header
    assert "max-age=0" in header
    assert db_session.query(UserSession).count() == 0
    assert client.get("/api/auth/me").status_code == 401


# --- 401 / 403 (Req 6.3, 6.4) ---


def test_me_without_session_is_401(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_with_session_returns_user(client, applicant):
    _login(client)
    response = client.get("/api/auth/me")
    assert response.status_code == 200
    assert response.json()["role"] == "applicant"


def test_wrong_role_is_403_and_right_role_is_200(client, applicant, officer):
    _login(client)
    assert client.get("/api/work-queue").status_code == 403
    client.cookies.clear()
    _login(client, email=OFFICER_EMAIL)
    assert client.get("/api/work-queue").status_code == 200


# --- Origin check (Req 6.5) ---


def test_allowed_origin_accepted(client, applicant):
    assert _login(client, headers={"Origin": FRONTEND_ORIGIN}).status_code == 200


def test_rejected_origin_gets_403(client, applicant):
    response = _login(client, headers={"Origin": "http://evil.example.test"})
    assert response.status_code == 403
    assert session_service.COOKIE_NAME not in response.cookies


def test_missing_origin_accepted(client, applicant):
    assert _login(client).status_code == 200
