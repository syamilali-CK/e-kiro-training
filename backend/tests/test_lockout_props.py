"""Property test for the lockout state machine.

Feature: login-and-registration, Property 4: Lockout state machine

**Validates: Requirements 3.1, 3.3, 3.4, 3.5**

Drives ``app/services/lockout.py`` the way the login flow does and compares
every step with a small independent model. All data is fictional.
"""

from datetime import datetime, timedelta

from hypothesis import given, settings, strategies as st

from app.services.lockout import is_locked, register_failure

START = datetime(2030, 1, 1, 9, 0, 0)
LOCK = timedelta(minutes=15)

# Each step: (seconds since the previous attempt, password is correct).
# Gaps range from 0 up to 20 minutes so attempts land before, exactly at and
# after the lock end.
steps = st.lists(
    st.tuples(
        st.one_of(
            st.integers(min_value=0, max_value=1200),
            st.sampled_from([0, 1, 899, 900, 901]),
        ),
        st.booleans(),
    ),
    max_size=60,
)


def login_with_lockout_functions(count, locked_until, now, correct):
    """Mirror of the login flow built on the lockout functions."""
    if is_locked(locked_until, now):
        return "rejected", count, locked_until
    if correct:
        return "ok", 0, None
    count, new_lock = register_failure(count, now)
    if new_lock is not None:
        locked_until = new_lock
    return "wrong", count, locked_until


@settings(max_examples=200, deadline=None)
@given(steps)
def test_lockout_state_machine_matches_model(sequence):
    # System under test state (what the users row would hold).
    count, locked_until = 0, None
    # Model state.
    streak, lock_end = 0, None

    now = START
    for gap, correct in sequence:
        now += timedelta(seconds=gap)

        # Model: attempts before lock_end are rejected, even when correct.
        if lock_end is not None and now < lock_end:
            expected = "rejected"
        else:
            if lock_end is not None:
                # First attempt at or after the lock end starts from 0.
                streak, lock_end = 0, None
            if correct:
                expected, streak = "ok", 0
            else:
                streak += 1
                expected = "wrong"
                if streak == 5:
                    lock_end = now + LOCK
                    streak = 0

        outcome, count, locked_until = login_with_lockout_functions(
            count, locked_until, now, correct
        )

        assert outcome == expected
        assert count == streak
        if lock_end is not None:
            assert locked_until == lock_end
            assert is_locked(locked_until, now)
        if outcome == "rejected":
            assert is_locked(locked_until, now)
        if outcome == "ok":
            assert count == 0
        if lock_end is None:
            assert not is_locked(locked_until, now)


@settings(max_examples=100, deadline=None)
@given(st.integers(min_value=0, max_value=100_000), st.integers(0, 4))
def test_fifth_consecutive_failure_locks_for_15_minutes(offset, prior):
    now = START + timedelta(seconds=offset)
    count = 0
    for _ in range(4):
        count, lock = register_failure(count, now)
        assert lock is None
    count, lock = register_failure(count, now)
    assert lock == now + LOCK
    assert count == 0
    # Rejected just before the end, evaluated normally at the end (Req 3.3, 3.4).
    assert is_locked(lock, lock - timedelta(seconds=1))
    assert not is_locked(lock, lock)
