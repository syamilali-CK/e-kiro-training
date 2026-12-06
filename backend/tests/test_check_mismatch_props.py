"""Property test for the mismatch check (fictional synthetic data only)."""

from hypothesis import given, settings, strategies as st

from app.services.document_checks import mismatch_flags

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
# Values that may be empty, blank, or arbitrary.
raw_values = st.one_of(
    st.just(""),
    st.text(alphabet=WS, max_size=3),
    names,
    ics,
    st.text(alphabet=LETTERS + "0123456789- ", max_size=20),
)
field_names = st.sampled_from(["full_name", "ic_number", "date_of_death"])
fields_st = st.lists(
    st.fixed_dictionaries(
        {"field_name": field_names, "value": raw_values, "confidence": st.just("high")}
    ),
    max_size=6,
)


def _norm_name(s: str) -> str:
    return " ".join(s.lower().split())


def _norm_ic(s: str) -> str:
    return "".join(c for c in s if c != "-" and not c.isspace())


def _field(name: str, value: str) -> dict:
    return {"field_name": name, "value": value, "confidence": "high"}


def _codes(flags) -> set[tuple[str, str]]:
    return {(f.field_name, f.code) for f in flags}


# Feature: document-upload, Property 5: Mismatch check
# **Validates: Requirements 6.4, 6.5, 6.6, 6.7, 6.8, 12.9**
@settings(max_examples=200)
@given(fields=fields_st, reg_name=names, reg_ic=ics)
def test_mismatch_flags_match_oracle(fields, reg_name, reg_ic):
    flags = mismatch_flags(fields, reg_name, reg_ic)
    expected: set[str] = set()
    for f in fields:
        v = f["value"]
        if v.strip() == "":
            continue
        if f["field_name"] == "full_name" and _norm_name(v) != _norm_name(reg_name):
            expected.add("full_name")
        if f["field_name"] == "ic_number" and _norm_ic(v) != _norm_ic(reg_ic):
            expected.add("ic_number")
    assert all(f.code == "mismatch" for f in flags)
    assert {f.field_name for f in flags} == expected
    assert len(flags) == len(expected)
    assert not any(f.field_name == "date_of_death" for f in flags)


# Feature: document-upload, Property 5: Mismatch check
# **Validates: Requirements 6.5, 6.6, 12.9**
@settings(max_examples=200)
@given(
    reg_name=names,
    reg_ic=ics,
    data=st.data(),
)
def test_case_whitespace_hyphen_only_differences_not_flagged(reg_name, reg_ic, data):
    case_fn = data.draw(st.sampled_from([str.upper, str.lower, str.swapcase]))
    sep = data.draw(st.text(alphabet=WS, min_size=1, max_size=3))
    pad_l = data.draw(st.text(alphabet=WS, max_size=3))
    pad_r = data.draw(st.text(alphabet=WS, max_size=3))
    name_variant = pad_l + case_fn(reg_name).replace(" ", sep) + pad_r

    ic_digits = reg_ic.replace("-", "")
    glue = data.draw(st.sampled_from(["", "-", " ", "- "]))
    ic_variant = glue.join([ic_digits[:6], ic_digits[6:8], ic_digits[8:]])

    fields = [_field("full_name", name_variant), _field("ic_number", ic_variant)]
    assert mismatch_flags(fields, reg_name, reg_ic) == []


# Feature: document-upload, Property 5: Mismatch check
# **Validates: Requirements 6.4, 6.7, 6.8**
@settings(max_examples=200)
@given(
    reg_name=names,
    reg_ic=ics,
    blank=st.text(alphabet=WS, max_size=3),
    dod=raw_values,
)
def test_empty_values_and_date_of_death_never_flagged(reg_name, reg_ic, blank, dod):
    fields = [
        _field("full_name", blank),
        _field("ic_number", blank),
        _field("date_of_death", dod),
    ]
    assert mismatch_flags(fields, reg_name, reg_ic) == []
    assert mismatch_flags([], reg_name, reg_ic) == []


# Feature: document-upload, Property 5: Mismatch check
# **Validates: Requirements 6.4, 6.5, 6.6**
@settings(max_examples=200)
@given(reg_name=names, reg_ic=ics, other_name=names, other_ic=ics)
def test_different_values_are_flagged(reg_name, reg_ic, other_name, other_ic):
    flags = mismatch_flags(
        [_field("full_name", other_name), _field("ic_number", other_ic)],
        reg_name,
        reg_ic,
    )
    got = _codes(flags)
    assert (("full_name", "mismatch") in got) == (
        _norm_name(other_name) != _norm_name(reg_name)
    )
    assert (("ic_number", "mismatch") in got) == (
        _norm_ic(other_ic) != _norm_ic(reg_ic)
    )
