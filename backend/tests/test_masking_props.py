"""Property test for IC masking (Req 7.3, 13.7). All IC numbers are fictional."""

import logging
import re

from hypothesis import given, settings, strategies as st

from app.services.masking import IC_PATTERN, IcMaskingFilter, mask_ic_number

digits = st.text(alphabet="0123456789", min_size=1, max_size=1)


def _digits(n: int) -> st.SearchStrategy[str]:
    return st.text(alphabet="0123456789", min_size=n, max_size=n)


valid_ic = st.builds(lambda a, b, c: f"{a}-{b}-{c}", _digits(6), _digits(2), _digits(4))

# Filler without digits, so it cannot extend an IC-shaped match.
filler = st.text(alphabet="abcdefghij .,:;=_()[]", max_size=15)


@st.composite
def log_text(draw):
    ics = draw(st.lists(valid_ic, min_size=1, max_size=4))
    parts = [draw(filler)]
    for ic in ics:
        parts.extend([ic, draw(filler)])
    return "".join(parts), ics


# Feature: login-and-registration, Property 15: IC masking
@settings(max_examples=200)
@given(ic=valid_ic)
def test_mask_ic_number_keeps_shape_and_last_four(ic):
    """Validates: Requirements 7.3, 13.7"""
    masked = mask_ic_number(ic)
    assert len(masked) == len(ic)
    assert masked == "******-**-" + ic[-4:]
    assert masked[-4:] == ic[-4:]
    assert re.fullmatch(r"\*{6}-\*{2}-\d{4}", masked)


# Feature: login-and-registration, Property 15: IC masking
@settings(max_examples=200)
@given(data=log_text())
def test_log_filter_masks_every_ic_and_keeps_last_four(data):
    """Validates: Requirements 7.3, 13.7"""
    text, ics = data
    record = logging.LogRecord("t", logging.INFO, __file__, 1, "%s", (text,), None)
    assert IcMaskingFilter().filter(record) is True
    output = record.getMessage()

    assert IC_PATTERN.search(output) is None
    for ic in ics:
        assert ic[:6] + "-" + ic[7:9] not in output
    assert re.findall(r"\*{6}-\*{2}-(\d{4})", output) == [ic[-4:] for ic in ics]
    assert len(output) == len(text)
