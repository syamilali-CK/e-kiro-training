import os
from collections.abc import Iterator

import pytest

# Test-only placeholder values. Real values come from .env through Compose.
os.environ.setdefault("SESSION_SECRET", "test-only-session-secret")
os.environ.setdefault("FRONTEND_ORIGIN", "http://localhost:5173")
os.environ.setdefault("COOKIE_SECURE", "false")
os.environ.setdefault("UPLOAD_DIR", "/data/uploads")
os.environ.setdefault("SAMPLE_DATA_DIR", "/sample-data")

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import URL, make_url  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.db import normalize_database_url  # noqa: E402


def _base_url() -> URL:
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        user = os.environ["POSTGRES_USER"]
        password = os.environ["POSTGRES_PASSWORD"]
        host = os.environ.get("POSTGRES_HOST", "127.0.0.1")
        port = os.environ.get("POSTGRES_PORT", "5432")
        db = os.environ["POSTGRES_DB"]
        url = f"postgresql://{user}:{password}@{host}:{port}/{db}"
        os.environ["DATABASE_URL"] = url
    return make_url(normalize_database_url(url))


_BASE = _base_url()
# The test database is named ${POSTGRES_DB}_test (the DATABASE_URL database name is POSTGRES_DB).
TEST_DB_NAME = f"{_BASE.database}_test"
TEST_URL = _BASE.set(database=TEST_DB_NAME)


@pytest.fixture(scope="session")
def test_database() -> Iterator[URL]:
    """Create ${POSTGRES_DB}_test if needed and migrate it to head."""
    admin = create_engine(_BASE, isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": TEST_DB_NAME}
        ).scalar()
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{TEST_DB_NAME}"'))
    admin.dispose()

    # Alembic's env.py reads DATABASE_URL, so point it at the test database for the migration.
    previous = os.environ["DATABASE_URL"]
    os.environ["DATABASE_URL"] = TEST_URL.render_as_string(hide_password=False)
    try:
        command.upgrade(Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini")), "head")
    finally:
        os.environ["DATABASE_URL"] = previous
    yield TEST_URL


@pytest.fixture(scope="session")
def engine(test_database: URL):
    eng = create_engine(test_database)
    yield eng
    eng.dispose()


@pytest.fixture
def db_session(engine) -> Iterator[Session]:
    """One session per test or example, rolled back afterwards (commits become savepoints)."""
    connection = engine.connect()
    outer = connection.begin()
    session = Session(
        bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
    )
    try:
        yield session
    finally:
        session.close()
        outer.rollback()
        connection.close()


@pytest.fixture(autouse=True)
def fast_argon2(monkeypatch: pytest.MonkeyPatch) -> None:
    """Use minimal argon2 cost in tests when the security module exists (task 3.1).

    The module must expose its hasher as `_hasher`.
    """
    try:
        from argon2 import PasswordHasher
        from app.services import security
    except ImportError:
        return
    if hasattr(security, "_hasher"):
        monkeypatch.setattr(
            security, "_hasher", PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)
        )
