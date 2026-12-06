# Feature: login-and-registration, Property 7: Session expiry
"""For any creation time t and now, a session is valid exactly when now < t + 8 hours.

**Validates: Requirements 5.5**
"""

from datetime import datetime, timedelta, timezone

from hypothesis import given, settings, strategies as st

from app.services.session_service import SESSION_LIFETIME, is_expired

_times = st.datetimes(
    min_value=datetime(2000, 1, 1),
    max_value=datetime(2100, 1, 1),
    timezones=st.just(timezone.utc),
)
# Offsets around the boundary so equality and +/- 1 microsecond are exercised.
_near = st.sampled_from(
    [timedelta(0), timedelta(microseconds=1), -timedelta(microseconds=1)]
)


def test_lifetime_is_eight_hours():
    assert SESSION_LIFETIME == timedelta(hours=8)


@settings(max_examples=200)
@given(t=_times, now=_times)
def test_session_valid_exactly_when_now_before_t_plus_8h(t, now):
    assert (not is_expired(t + SESSION_LIFETIME, now)) == (
        now < t + timedelta(hours=8)
    )


@settings(max_examples=200)
@given(t=_times, delta=_near)
def test_boundary(t, delta):
    now = t + timedelta(hours=8) + delta
    assert (not is_expired(t + SESSION_LIFETIME, now)) == (delta < timedelta(0))
