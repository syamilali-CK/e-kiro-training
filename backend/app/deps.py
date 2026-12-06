"""FastAPI dependencies: database session, current user (401), role guard (403)."""

from collections.abc import Callable, Iterator

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import User
from app.services import session_service

_CLEAR_COOKIE = (
    f"{session_service.COOKIE_NAME}=; Max-Age=0; Path=/; HttpOnly; SameSite=Lax"
)


def get_db() -> Iterator[Session]:
    yield from get_session()


def current_user(
    db: Session = Depends(get_db),
    session_cookie: str | None = Cookie(default=None, alias=session_service.COOKIE_NAME),
) -> User:
    """Return the signed-in user or raise 401 (Req 6.3).

    An expired row is deleted by ``resolve_session``. The commit keeps that
    deletion, and the response clears the cookie.
    """
    user = session_service.resolve_session(db, session_cookie)
    if user is None:
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"Set-Cookie": _CLEAR_COOKIE},
        )
    return user


def require_role(*roles: str) -> Callable[[User], User]:
    """Dependency factory: 403 unless the user's role is one of ``roles`` (Req 6.4)."""

    def checker(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden"
            )
        return user

    return checker
