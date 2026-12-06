"""Login flow (Design: Login sequence). Requirements 2.1-2.4, 3.1-3.5, 3.7."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User
from app.services import lockout, session_service
from app.services.security import DUMMY_HASH, verify_password

INVALID_CREDENTIALS_MESSAGE = "Invalid email or password"


class InvalidCredentials(Exception):
    """Unknown email, inactive user or wrong password. One body for all (Req 2.2-2.4)."""


class AccountLocked(Exception):
    def __init__(self, minutes: int) -> None:
        super().__init__(minutes)
        self.minutes = minutes

    @property
    def message(self) -> str:
        return f"Account locked. Try again in {self.minutes} minutes."


def login(
    db: Session, email: str, password: str, now: datetime | None = None
) -> tuple[User, str]:
    """Authenticate and create a session. Returns ``(user, signed_cookie_value)``.

    Commits on every outcome that changes state (failure counters, lock, session).
    Raises ``InvalidCredentials`` (401) or ``AccountLocked`` (423).
    """
    now = now or datetime.now(timezone.utc)
    user = db.execute(
        select(User).where(User.email == email.strip().lower()).with_for_update()
    ).scalar_one_or_none()

    if user is None or not user.is_active:
        # Spend the same hashing time so the response does not reveal the account.
        verify_password(password, DUMMY_HASH)
        db.rollback()
        raise InvalidCredentials

    if lockout.is_locked(user.locked_until, now):
        minutes = lockout.remaining_minutes(user.locked_until, now)
        db.rollback()
        raise AccountLocked(minutes)

    # A past locked_until counts as unlocked (Req 3.4).
    if user.locked_until is not None:
        user.locked_until = None

    if not verify_password(password, user.password_hash):
        user.failed_login_count, user.locked_until = lockout.register_failure(
            user.failed_login_count, now
        )
        db.commit()
        raise InvalidCredentials

    user.failed_login_count = 0
    user.locked_until = None
    cookie_value = session_service.create_session(db, user, now)
    db.commit()
    return user, cookie_value
