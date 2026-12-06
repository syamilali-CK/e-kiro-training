from datetime import datetime, timedelta, timezone

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from hypothesis import given, settings
from hypothesis import strategies as st

from app.deps import current_user, get_db, require_role
from app.models import User, UserSession
from app.services import session_service as ss

T0 = datetime(2025, 1, 1, tzinfo=timezone.utc)


def _user(db, role="applicant", email="applicant1@example.test") -> User:
    user = User(email=email, name="Aminah Binti Test", password_hash="x", role=role)
    db.add(user)
    db.flush()
    return user


# Feature: login-and-registration, Property 7: valid exactly when now < t + 8 hours
# **Validates: Requirements 5.5**
@settings(max_examples=100)
@given(
    t=st.datetimes(min_value=datetime(2000, 1, 1), max_value=datetime(2100, 1, 1)),
    offset=st.integers(min_value=-10 * 3600, max_value=10 * 3600),
)
def test_expiry_property(t, offset):
    expires = t + ss.SESSION_LIFETIME
    now = expires + timedelta(seconds=offset)
    assert ss.is_expired(expires, now) == (not now < expires)


def test_create_resolve_delete(db_session):
    user = _user(db_session)
    cookie = ss.create_session(db_session, user, T0)
    row = db_session.query(UserSession).one()
    raw = ss.unsign_token(cookie)
    assert raw and row.token_hash == ss.hash_token(raw) and raw not in row.token_hash
    assert row.expires_at - T0 == timedelta(hours=8)
    assert ss.resolve_session(db_session, cookie, T0 + timedelta(hours=7)).id == user.id
    assert ss.delete_session(db_session, cookie) is True
    assert ss.resolve_session(db_session, cookie, T0) is None


def test_expired_row_removed_and_forged_rejected(db_session):
    user = _user(db_session)
    cookie = ss.create_session(db_session, user, T0)
    assert ss.resolve_session(db_session, cookie + "x", T0) is None
    assert ss.resolve_session(db_session, cookie, T0 + timedelta(hours=8)) is None
    assert db_session.query(UserSession).count() == 0


def test_login_removes_expired_rows(db_session):
    user = _user(db_session)
    ss.create_session(db_session, user, T0)
    ss.create_session(db_session, user, T0 + timedelta(hours=9))
    assert db_session.query(UserSession).count() == 1


def test_deps_401_and_403(db_session):
    app = FastAPI()
    app.dependency_overrides[get_db] = lambda: db_session

    @app.get("/me")
    def me(user: User = Depends(current_user)):
        return {"role": user.role}

    @app.get("/officer")
    def officer(user: User = Depends(require_role("officer"))):
        return {"ok": True}

    user = _user(db_session)
    cookie = ss.create_session(db_session, user)
    client = TestClient(app)
    assert client.get("/me").status_code == 401
    assert client.get("/officer").status_code == 401
    client.cookies.set(ss.COOKIE_NAME, cookie)
    assert client.get("/me").status_code == 200
    assert client.get("/officer").status_code == 403
