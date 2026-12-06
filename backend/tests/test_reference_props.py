"""Property test for reference numbers (fictional data only)."""
import re

from hypothesis import given, settings, strategies as st

from app.services.reference_number import format_reference, parse_reference

years = st.integers(min_value=2000, max_value=9999)
seqs = st.integers(min_value=1, max_value=99999)


# Feature: login-and-registration, Property 13: Reference number format and order
# **Validates: Requirements 12.2, 12.3**
@settings(max_examples=200)
@given(year=years, n=seqs, m=seqs)
def test_reference_format_roundtrip_and_order(year, n, m):
    ref = format_reference(year, n)
    match = re.fullmatch(r"EF-(\d{4})-(\d{4,})", ref)
    assert match is not None
    assert int(match.group(1)) == year
    assert match.group(2) == str(n).zfill(4)
    assert parse_reference(ref) == (year, n)

    if n < m:
        a = parse_reference(format_reference(year, n))
        b = parse_reference(format_reference(year, m))
        assert a < b
