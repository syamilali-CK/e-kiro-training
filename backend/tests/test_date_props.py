"""Property test for the date-of-death validator (fictional data only)."""

from datetime import date

from hypothesis import given, settings
from hypothesis import strategies as st

from app.services.case_validation import validate_date_of_death

dates = st.dates(min_value=date(1900, 1, 1), max_value=date(2100, 12, 31))


# Feature: login-and-registration, Property 9: Date of death is not in the future
# **Validates: Requirements 9.4, 18.8**
@settings(max_examples=200)
@given(d=dates, today=dates)
def test_date_of_death_rejected_exactly_when_after_today(d: date, today: date) -> None:
    assert validate_date_of_death(d, today) == (not (d > today))
