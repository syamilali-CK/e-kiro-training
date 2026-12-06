"""Server-side sessions referenced by a signed, opaque cookie value.

Design: "Session handling decision". The cookie holds ``sign(raw_token)``. The
``sessions`` table stores only ``sha256(raw_token)``, so a database leak does
not yield usable cookies. Expiry is absolute (8 hours, no renewal, Req 5.5).
"""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from itsdangerous import BadSignature, URLSafeSerializer
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import User, UserSession

COOKIE_NAME = "efaraid_session"
SESSION_LIFETIME = timedelta(hours=8)
COOKIE_MAX_AGE = int(SESSION_LIFETIME.total_seconds())  # 28800

_SALT = "efaraid-session"


def _serializer(secret: str | None = None) -> URLSafeSerializer:
    return URLSafeSerializer(secret or get_settings().session_secret, salt=_SALT)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def is_expired(expires_at: datetime, now: datetime) -> bool:
    """Pure check: a session is valid exactly while ``now < expires_at`` (Req 5.5)."""
    return now >= expires_at


def _now() -> datetime:
    return datetime.now(timezone.utc)


def sign_token(raw_token: str, secret: str | None = None) -> str:
    return _serializer(secret).dumps(raw_token)


def unsign_token(cookie_value: str | None, secret: str | None = None) -> str | None:
    """Return the raw token, or ``None`` for a missing or forged value."""
    if not cookie_value:
        return None
    try:
        raw = _serializer(secret).loads(cookie_value)
    except BadSignature:
        return None
    return raw if isinstance(raw, str) and raw else None


def delete_expired(db: Session, now: datetime | None = None) -> int:
    """Remove every expired session row. Returns the number removed."""
    result = db.execute(
        delete(UserSession).where(UserSession.expires_at <= (now or _now()))
    )
    return result.rowcount or 0


def create_session(db: Session, user: User, now: datetime | None = None) -> str:
    """Create a session row and return the signed cookie value.

    Expired rows are removed first (Design: "deleted when found and on login").
    """
    now = now or _now()
    delete_expired(db, now)
    raw_token = secrets.token_urlsafe(32)
    db.add(
        UserSession(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            created_at=now,
            expires_at=now + SESSION_LIFETIME,
        )
    )
    db.flush()
    return sign_token(raw_token)


def resolve_session(
    db: Session, cookie_value: str | None, now: datetime | None = None
) -> User | None:
    """Return the active user for a valid cookie, else ``None``.

    An expired row is deleted when found. Forged values never reach the database.
    """
    raw_token = unsign_token(cookie_value)
    if raw_token is None:
        return None
    now = now or _now()
    row = db.execute(
        select(UserSession).where(UserSession.token_hash == hash_token(raw_token))
    ).scalar_one_or_none()
    if row is None:
        return None
    if is_expired(row.expires_at, now):
        db.delete(row)
        db.flush()
        return None
    user = db.get(User, row.user_id)
    if user is None or not user.is_active:
        return None
    return user


def delete_session(db: Session, cookie_value: str | None) -> bool:
    """Delete the session behind a cookie value. Returns True if a row was removed."""
    raw_token = unsign_token(cookie_value)
    if raw_token is None:
        return False
    result = db.execute(
        delete(UserSession).where(UserSession.token_hash == hash_token(raw_token))
    )
    return bool(result.rowcount)
