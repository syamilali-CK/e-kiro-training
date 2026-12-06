"""Property test for IC number format (fictional data only)."""

from hypothesis import given, settings, strategies as st

from app.services.case_validation import validate_ic_number

ASCII_DIGITS = "0123456789"
digits = st.text(alphabet=ASCII_DIGITS)


def _oracle(s: str) -> bool:
    """Independent definition: 6 digits, '-', 2 digits, '-', 4 digits, nothing else."""
    if len(s) != 14:
        return False
    return (
        all(c in ASCII_DIGITS for c in s[0:6])
        and s[6] == "-"
        and all(c in ASCII_DIGITS for c in s[7:9])
        and s[9] == "-"
        and all(c in ASCII_DIGITS for c in s[10:14])
    )


# Well-formed values.
valid_st = st.builds(
    lambda a, b, c: f"{a}-{b}-{c}",
    st.text(alphabet=ASCII_DIGITS, min_size=6, max_size=6),
    st.text(alphabet=ASCII_DIGITS, min_size=2, max_size=2),
    st.text(alphabet=ASCII_DIGITS, min_size=4, max_size=4),
)

# Near misses: valid values with a suffix/prefix/mutation, plus arbitrary text.
near_miss_st = st.one_of(
    st.builds(lambda v, x: v + x, valid_st, st.sampled_from(["\n", " ", "0", "-", "\r\n", "\x00"])),
    st.builds(lambda v, x: x + v, valid_st, st.sampled_from(["\n", " ", "0", "-"])),
    st.builds(lambda a, b, c: f"{a}-{b}-{c}", digits, digits, digits),
    st.builds(lambda a, b, c: f"{a}{b}{c}", digits, digits, digits),
    st.builds(lambda v, i, ch: v[:i] + ch + v[i + 1:], valid_st, st.integers(0, 13), st.characters()),
    st.text(),
)


# Feature: login-and-registration, Property 8: IC number format
# **Validates: Requirements 9.3, 18.7**
@settings(max_examples=200)
@given(value=st.one_of(valid_st, near_miss_st))
def test_ic_number_accepts_exactly_the_format(value: str) -> None:
    assert validate_ic_number(value) is _oracle(value)


def test_ic_number_examples() -> None:
    assert validate_ic_number("000000-00-0000")
    assert not validate_ic_number("000000-00-0000\n")
    assert not validate_ic_number("٠٠٠٠٠٠-٠٠-٠٠٠٠")  # non-ASCII digits
