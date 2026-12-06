"""Unit tests for app.seed. Requirements 15.1, 15.2, 15.3, 15.5. Fictional data only."""

import pytest
from sqlalchemy import func, select

from app import seed as seed_module
from app.models import User
from app.services.security import verify_password

# Test-only placeholders, not real secrets.
PLACEHOLDERS = {
    "SEED_APPLICANT_PASSWORD": "placeholder-applicant-1",
    "SEED_APPLICANT2_PASSWORD": "placeholder-applicant-2",
    "SEED_OFFICER_PASSWORD": "placeholder-officer",
    "SEED_ADMIN_PASSWORD": "placeholder-admin",
}


@pytest.fixture
def passwords(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    for name, value in PLACEHOLDERS.items():
        monkeypatch.setenv(name, value)
    return seed_module._read_passwords()


def _count(db) -> int:
    return db.scalar(select(func.count()).select_from(User))


def test_seed_creates_four_users_with_expected_roles(db_session, passwords):
    created = seed_module.seed(db_session, passwords)
    assert len(created) == 4
    roles = sorted(u.role for u in db_session.scalars(select(User)))
    assert roles == ["administrator", "applicant", "applicant", "officer"]
    assert all(u.email.endswith("@example.test") for u in db_session.scalars(select(User)))


def test_seed_twice_leaves_exactly_four_users(db_session, passwords):
    seed_module.seed(db_session, passwords)
    second = seed_module.seed(db_session, passwords)
    assert second == []
    assert _count(db_session) == 4


def test_stored_hashes_are_argon2_and_differ_from_plain_values(db_session, passwords):
    seed_module.seed(db_session, passwords)
    plain = set(PLACEHOLDERS.values())
    for user in db_session.scalars(select(User)):
        assert user.password_hash not in plain
        assert user.password_hash.startswith("$argon2")
        assert not any(p in user.password_hash for p in plain)
    for email, _name, _role, var in seed_module.SEED_USERS:
        user = db_session.scalar(select(User).where(User.email == email))
        assert verify_password(PLACEHOLDERS[var], user.password_hash)


def test_missing_seed_variable_aborts(monkeypatch):
    for name in PLACEHOLDERS:
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(SystemExit):
        seed_module._read_passwords()
