import os
from dataclasses import dataclass
from functools import lru_cache

REQUIRED_VARIABLES = ("DATABASE_URL", "SESSION_SECRET", "FRONTEND_ORIGIN", "COOKIE_SECURE")
REQUIRED_VARIABLES += ("UPLOAD_DIR", "SAMPLE_DATA_DIR")


class ConfigError(RuntimeError):
    """Raised when required configuration is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    database_url: str
    session_secret: str
    frontend_origin: str
    cookie_secure: bool
    upload_dir: str
    sample_data_dir: str


def load_settings(environ: dict[str, str] | None = None) -> Settings:
    env = os.environ if environ is None else environ
    values = {name: (env.get(name) or "").strip() for name in REQUIRED_VARIABLES}
    missing = [name for name, value in values.items() if not value]
    if missing:
        raise ConfigError(
            "Missing required environment variable(s): "
            + ", ".join(missing)
            + ". Copy .env.example to .env and fill them in."
        )

    cookie_secure = values["COOKIE_SECURE"].lower()
    if cookie_secure not in ("true", "false"):
        raise ConfigError("COOKIE_SECURE must be 'true' or 'false'")

    return Settings(
        database_url=values["DATABASE_URL"],
        session_secret=values["SESSION_SECRET"],
        frontend_origin=values["FRONTEND_ORIGIN"].rstrip("/"),
        cookie_secure=cookie_secure == "true",
        upload_dir=values["UPLOAD_DIR"],
        sample_data_dir=values["SAMPLE_DATA_DIR"],
    )


@lru_cache
def get_settings() -> Settings:
    return load_settings()
