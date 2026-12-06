"""Property test for remaining lockout minutes (fictional data only)."""

import math
from datetime import datetime, timedelta, timezone

from hypothesis import given, settings, strategies as st

from app.services.lockout import remaining_minutes

# Fixed fictional lock-end instants; the property is about the offset.
locked_until_st = st.datetimes(
    min_value=datetime(2000, 1, 1),
    max_value=datetime(2100, 1, 1),
    timezones=st.just(timezone.utc),
)


# Feature: login-and-registration, Property 5: Remaining lockout minutes round up
# **Validates: Requirements 3.2**
@settings(max_examples=200)
@given(
    locked_until=locked_until_st,
    # Microseconds remaining, from 1 µs to 15 min (lock started <= 15 min ago).
    remaining_us=st.integers(min_value=1, max_value=15 * 60 * 1_000_000),
)
def test_remaining_minutes_rounds_up_within_15(locked_until, remaining_us):
    now = locked_until - timedelta(microseconds=remaining_us)
    result = remaining_minutes(locked_until, now)

    seconds = (locked_until - now).total_seconds()
    assert result == math.ceil(seconds / 60)
    assert 1 <= result <= 15


# Feature: login-and-registration, Property 5: Remaining lockout minutes round up
# **Validates: Requirements 3.2**
@settings(max_examples=100)
@given(
    locked_until=locked_until_st,
    remaining_s=st.integers(min_value=1, max_value=24 * 3600),
)
def test_remaining_minutes_equals_ceil_for_any_earlier_now(locked_until, remaining_s):
    now = locked_until - timedelta(seconds=remaining_s)
    assert remaining_minutes(locked_until, now) == math.ceil(remaining_s / 60)
