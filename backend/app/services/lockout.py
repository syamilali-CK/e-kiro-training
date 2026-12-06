"""Account lockout rules as pure functions.

Nothing here reads the clock or the database. The caller passes ``now`` and
stores the returned values in ``users.failed_login_count`` and
``users.locked_until`` (Req 3.7).
"""

import math
from datetime import datetime, timedelta

MAX_FAILURES = 5
LOCK_DURATION = timedelta(minutes=15)


def register_failure(
    failed_count: int, now: datetime
) -> tuple[int, datetime | None]:
    """Record one failed login.

    Returns ``(new_failed_count, locked_until)``. The 5th consecutive failure
    starts a 15-minute lock and resets the count to 0, so the first attempt
    after the lock ends is evaluated with a count of 0 (Req 3.1, 3.4).
    Before the threshold, ``locked_until`` is ``None``.
    """
    new_count = failed_count + 1
    if new_count >= MAX_FAILURES:
        return 0, now + LOCK_DURATION
    return new_count, None


def is_locked(locked_until: datetime | None, now: datetime) -> bool:
    """True while ``now`` is before ``locked_until`` (Req 3.3).

    At or after ``locked_until`` the lock is over (Req 3.4).
    """
    return locked_until is not None and now < locked_until


def remaining_minutes(locked_until: datetime, now: datetime) -> int:
    """Whole minutes left in the lock, rounded up, never below 1 (Req 3.2).

    Intended for use while ``is_locked`` is true.
    """
    seconds = (locked_until - now).total_seconds()
    return max(1, math.ceil(seconds / 60))
