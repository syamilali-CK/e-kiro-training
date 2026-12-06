"""Property test for check composition (fictional synthetic data only)."""

import copy
import re

from hypothesis import given, settings, strategies as st

from app.services.document_checks import (
    CODE_ORDER,
    FIELD_ORDER,
    mismatch_flags,
    missing_flags,
    run_checks,
    uncertain_flags,
)

LETTERS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
WS = " \t\n"

words = st.text(alphabet=LETTERS, min_size=1, max_size=8)
names = st.lists(words, min_size=1, max_size=4).map(" ".join)
ics = st.builds(
    lambda a, b, c: f"{a}-{b}-{c}",
    st.text(alphabet="0123456789", min_size=6, max_size=6),
    st.text(alphabet="0123456789", min_size=2, max_size=2),
    st.text(alphabet="0123456789", min_size=4, max_size=4),
)
raw_values = st.one_of(
    st.just(""),
    st.text(alphabet=WS, max_size=3),
    names,
    ics,
    st.text(alphabet=LETTERS + "0123456789- ", max_size=20),
)
field_names = st.sampled_from(["full_name", "ic_number", "date_of_death"])
doc_types = st.sampled_from(["death_certificate", "ic_copy", "other"])
fields_st = st.lists(
    st.fixed_dictionaries(
        {
            "field_name": field_names,
            "value": raw_values,
            "source_text": st.text(alphabet=LETTERS + " ", max_size=10),
            "confidence": st.sampled_from(["high", "medium", "low"]),
        }
    ),
    max_size=8,
)

# Twelve digits, with or without hyphens or spaces between the groups.
IC_SHAPE = re.compile(r"\d{6}[-\s]?\d{2}[-\s]?\d{4}")


def _key(f):
    return (f.field_name, f.code)


def _rank(f):
    return (FIELD_ORDER.index(f.field_name), CODE_ORDER.index(f.code))


# Feature: document-upload, Property 6: Check composition
# **Validates: Requirements 6.1, 6.7, 6.9, 6.10, 6.11, 6.12**
@settings(max_examples=200)
@given(doc_type=doc_types, fields=fields_st, reg_name=names, reg_ic=ics)
def test_run_checks_composition(doc_type, fields, reg_name, reg_ic):
    before = copy.deepcopy(fields)
    flags = run_checks(doc_type, fields, reg_name, reg_ic)

    # Input is not modified.
    assert fields == before

    # Deterministic.
    assert run_checks(doc_type, fields, reg_name, reg_ic) == flags

    # Exactly the union of the three checks.
    union = (
        missing_flags(doc_type, fields)
        + uncertain_flags(fields)
        + mismatch_flags(fields, reg_name, reg_ic)
    )
    assert {_key(f) for f in flags} == {_key(f) for f in union}

    # No duplicate (field_name, code).
    keys = [_key(f) for f in flags]
    assert len(keys) == len(set(keys))

    # Fixed order: field first, then code.
    assert flags == sorted(flags, key=_rank)

    # A missing field never also carries uncertain or mismatch.
    missing = {f.field_name for f in flags if f.code == "missing"}
    for f in flags:
        if f.field_name in missing:
            assert f.code == "missing"

    # Messages never hold an IC-shaped digit sequence.
    for f in flags:
        assert not IC_SHAPE.search(f.message)
        assert not re.search(r"\d{12}", f.message)
