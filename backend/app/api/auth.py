"""Auth endpoints (Design: HTTP API). Requirements 2.1, 5.1, 5.2, 5.6."""

from fastapi import APIRouter, Cookie, Depends, Response
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.deps import current_user, get_db
from app.models import User
from app.schemas.auth import LoginRequest, UserResponse
from app.schemas.errors import MessageResponse
from app.services import auth_service, session_service

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _set_session_cookie(response: Response, value: str) -> None:
    response.set_cookie(
        key=session_service.COOKIE_NAME,
        value=value,
        max_age=session_service.COOKIE_MAX_AGE,
        path="/",
        httponly=True,
        samesite="lax",
        secure=get_settings().cookie_secure,
    )


def _clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=session_service.COOKIE_NAME,
        path="/",
        httponly=True,
        samesite="lax",
        secure=get_settings().cookie_secure,
    )


@router.post(
    "/login",
    response_model=UserResponse,
    responses={401: {"model": MessageResponse}, 423: {"model": MessageResponse}},
)
def login(
    payload: LoginRequest, response: Response, db: Session = Depends(get_db)
):
    try:
        user, cookie_value = auth_service.login(db, payload.email, payload.password)
    except auth_service.InvalidCredentials:
        return JSONResponse(
            status_code=401,
            content={"message": auth_service.INVALID_CREDENTIALS_MESSAGE},
        )
    except auth_service.AccountLocked as locked:
        return JSONResponse(status_code=423, content={"message": locked.message})
    _set_session_cookie(response, cookie_value)
    return UserResponse(name=user.name, role=user.role)


@router.post("/logout", status_code=204)
def logout(
    db: Session = Depends(get_db),
    _user: User = Depends(current_user),
    session_cookie: str | None = Cookie(default=None, alias=session_service.COOKIE_NAME),
) -> Response:
    session_service.delete_session(db, session_cookie)
    db.commit()
    response = Response(status_code=204)
    _clear_session_cookie(response)
    return response


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(current_user)) -> UserResponse:
    return UserResponse(name=user.name, role=user.role)
