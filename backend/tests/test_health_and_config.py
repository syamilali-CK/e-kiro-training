import pytest
from fastapi.testclient import TestClient

from app.config import ConfigError, load_settings
from app.main import create_app

VALID = {
    "DATABASE_URL": "postgresql://user:pw@db:5432/x",
    "SESSION_SECRET": "placeholder",
    "FRONTEND_ORIGIN": "http://localhost:5173/",
    "COOKIE_SECURE": "true",
    "UPLOAD_DIR": "/data/uploads",
    "SAMPLE_DATA_DIR": "/sample-data",
}


def test_health_returns_ok() -> None:
    response = TestClient(create_app()).get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_load_settings_reads_all_values() -> None:
    settings = load_settings(VALID)
    assert settings.cookie_secure is True
    assert settings.frontend_origin == "http://localhost:5173"


@pytest.mark.parametrize("name", sorted(VALID))
def test_load_settings_fails_when_variable_missing(name: str) -> None:
    env = {k: v for k, v in VALID.items() if k != name}
    with pytest.raises(ConfigError, match=name):
        load_settings(env)


def test_load_settings_rejects_bad_cookie_secure() -> None:
    with pytest.raises(ConfigError, match="COOKIE_SECURE"):
        load_settings({**VALID, "COOKIE_SECURE": "yes"})


def test_test_database_fixture_is_isolated(db_session) -> None:
    from sqlalchemy import text

    assert db_session.execute(text("SELECT current_database()")).scalar().endswith("_test")
