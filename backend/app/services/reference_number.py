"""Case reference numbers: EF-{year}-{n:04d}."""

import re

from sqlalchemy import text
from sqlalchemy.orm import Session

_REFERENCE_RE = re.compile(r"EF-(\d{4})-(\d{4,})")

_NEXT_SQL = text(
    "INSERT INTO reference_counters (year, last_value) VALUES (:year, 1) "
    "ON CONFLICT (year) DO UPDATE "
    "SET last_value = reference_counters.last_value + 1 "
    "RETURNING last_value"
)


def format_reference(year: int, n: int) -> str:
    return f"EF-{year}-{n:04d}"


def parse_reference(reference: str) -> tuple[int, int]:
    match = _REFERENCE_RE.fullmatch(reference)
    if match is None:
        raise ValueError(f"Invalid reference number: {reference!r}")
    return int(match.group(1)), int(match.group(2))


def next_reference(db: Session, year: int) -> str:
    """Allocate the next number for `year` in the caller's transaction.

    Does not commit. The row lock serialises concurrent callers, and a
    rollback by the caller releases the number.
    """
    n = db.execute(_NEXT_SQL, {"year": year}).scalar_one()
    return format_reference(year, n)
