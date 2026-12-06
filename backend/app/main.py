import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api import auth, cases, health, work_queue
from app.config import get_settings
from app.schemas.errors import clean_message, field_path
from app.services.masking import install_ic_masking_filter

logger = logging.getLogger("app")

STATE_CHANGING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Return ``{"errors": [{field, message}]}``. Input values are never echoed."""
    errors = [
        {"field": field_path(err["loc"]), "message": clean_message(err["msg"])}
        for err in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"errors": errors})


async def database_error_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    """Generic 500. No SQL, parameters or exception text reach the client or the log."""
    logger.error("Database error (%s) on %s", type(exc).__name__, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"message": "Something went wrong. Please try again."},
    )


def create_app() -> FastAPI:
    # Fail at start when required configuration is missing.
    settings = get_settings()
    install_ic_masking_filter()

    application = FastAPI(title="e-Faraid", docs_url=None, redoc_url=None)
    application.add_exception_handler(RequestValidationError, validation_error_handler)
    application.add_exception_handler(SQLAlchemyError, database_error_handler)

    @application.middleware("http")
    async def origin_check(request: Request, call_next):
        """Second CSRF layer: reject a present Origin that is not FRONTEND_ORIGIN."""
        if request.method in STATE_CHANGING_METHODS:
            origin = request.headers.get("origin")
            if origin is not None and origin.rstrip("/") != settings.frontend_origin:
                return JSONResponse(status_code=403, content={"message": "Forbidden"})
        return await call_next(request)

    # Added last so it is the outermost layer and handles preflight first.
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type"],
    )

    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(cases.router)
    application.include_router(work_queue.router)
    return application


app = create_app()
