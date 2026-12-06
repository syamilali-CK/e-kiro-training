"""Idempotent seed of four fictional users. Run: python -m app.seed

Requirements 15.1-15.6. All names and emails are fictional (example.test).
Passwords come from SEED_* environment variables and are stored only as
argon2id hashes. Passwords are never printed.
"""

import os
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session_factory
from app.models import User
from app.services.security import hash_password

# (email, name, role, password environment variable)
SEED_USERS = [
    ("applicant1@example.test", "Aminah Binti Test", "applicant", "SEED_APPLICANT_PASSWORD"),
    ("applicant2@example.test", "Badrul Bin Sample", "applicant", "SEED_APPLICANT2_PASSWORD"),
    ("officer@example.test", "Officer Fiktif", "officer", "SEED_OFFICER_PASSWORD"),
    ("admin@example.test", "Admin Fiktif", "administrator", "SEED_ADMIN_PASSWORD"),
]


def _read_passwords() -> dict[str, str]:
    missing = [var for _, _, _, var in SEED_USERS if not os.environ.get(var)]
    if missing:
        raise SystemExit(
            "Seed failed: missing environment variable(s): "
            + ", ".join(missing)
            + ". Copy .env.example to .env."
        )
    return {var: os.environ[var] for _, _, _, var in SEED_USERS}


def seed(session: Session, passwords: dict[str, str]) -> list[str]:
    """Create missing users. Returns the emails created."""
    created: list[str] = []
    for email, name, role, var in SEED_USERS:
        existing = session.scalar(select(User.id).where(User.email == email))
        if existing is not None:
            continue
        session.add(
            User(
                email=email,
                name=name,
                role=role,
                password_hash=hash_password(passwords[var]),
            )
        )
        created.append(email)
    session.commit()
    return created


def main() -> int:
    passwords = _read_passwords()
    with get_session_factory()() as session:
        created = seed(session, passwords)
    print(f"Seed done: {len(created)} created, {len(SEED_USERS) - len(created)} already present.")
    for email in created:
        print(f"  created {email}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
