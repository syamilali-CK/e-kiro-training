"""Pure case validators (Req 9.2-9.8, 10.5-10.8, 11.2).

No database or request objects. ``validate_case_payload`` takes a plain mapping
(or a Pydantic model) and returns one error per invalid field.
"""

import re
from collections.abc import Mapping
from datetime import date, datetime, timedelta, timezone
from typing import Any

from app.schemas.case import (
    MAX_HEIRS,
    NAME_MAX_LENGTH,
    RELATIONSHIP_CODES,
    STATE_CODES,
)
from app.schemas.errors import FieldError

# fullmatch, so a trailing newline is rejected (``$`` would allow it).
IC_PATTERN = re.compile(r"[0-9]{6}-[0-9]{2}-[0-9]{4}", re.ASCII)

try:
    from zoneinfo import ZoneInfo

    _KL = ZoneInfo("Asia/Kuala_Lumpur")
except Exception:  # tz database missing; Malaysia has no DST, so UTC+8 is exact
    _KL = timezone(timedelta(hours=8))


def today_in_kuala_lumpur(now: datetime | None = None) -> date:
    """Calendar date in Asia/Kuala_Lumpur. ``now`` is for tests."""
    moment = now if now is not None else datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(_KL).date()


def validate_ic_number(value: Any) -> bool:
    """True exactly when ``value`` is six digits, hyphen, two digits, hyphen, four digits."""
    return isinstance(value, str) and IC_PATTERN.fullmatch(value) is not None


def validate_date_of_death(d: date, today: date) -> bool:
    """True unless ``d`` is strictly later than ``today``."""
    return d <= today


def _get(data: Any, key: str) -> Any:
    if data is None:
        return None
    if isinstance(data, Mapping):
        return data.get(key)
    return getattr(data, key, None)


def _name_ok(value: Any) -> bool:
    return isinstance(value, str) and 1 <= len(value) <= NAME_MAX_LENGTH


def _parse_date(value: Any) -> date | None:
    if isinstance(value, datetime):
        return None
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError:
            return None
    return None


def validate_case_payload(payload: Any, today: date) -> list[FieldError]:
    """Return one ``FieldError`` per invalid field, in a stable order."""
    errors: list[FieldError] = []

    def add(field: str, message: str) -> None:
        errors.append(FieldError(field=field, message=message))

    deceased = _get(payload, "deceased")

    if not _name_ok(_get(deceased, "full_name")):
        add("deceased.full_name", "Enter a full name of 1 to 200 characters")

    if not validate_ic_number(_get(deceased, "ic_number")):
        add("deceased.ic_number", "Use the format 000000-00-0000")

    raw_date = _get(deceased, "date_of_death")
    parsed = _parse_date(raw_date)
    if parsed is None:
        add("deceased.date_of_death", "Enter a valid date of death")
    elif not validate_date_of_death(parsed, today):
        add("deceased.date_of_death", "Date of death cannot be in the future")

    if _get(deceased, "state") not in STATE_CODES:
        add("deceased.state", "Select a state")

    if _get(payload, "applicant_relationship") not in RELATIONSHIP_CODES:
        add("applicant_relationship", "Select a relationship")

    heirs = _get(payload, "heirs")
    if not isinstance(heirs, (list, tuple)) or len(heirs) < 1:
        add("heirs", "Add at least one heir")
    elif len(heirs) > MAX_HEIRS:
        add("heirs", f"Declare at most {MAX_HEIRS} heirs")
    else:
        for index, heir in enumerate(heirs):
            if not _name_ok(_get(heir, "name")):
                add(f"heirs[{index}].name", "Enter a name of 1 to 200 characters")
            if _get(heir, "relationship") not in RELATIONSHIP_CODES:
                add(f"heirs[{index}].relationship", "Select a relationship")

    return errors
