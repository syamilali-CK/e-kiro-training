"""Property test for the Uncertain_Check (document-upload design, Property 4)."""

from hypothesis import given, settings
from hypothesis import strategies as st

from app.services.document_checks import uncertain_flags

FIELD_NAMES = ("full_name", "ic_number", "date_of_death")

# Fictional synthetic values only. Empty and white-space-only values are included.
values = st.one_of(
    st.just(""),
    st.text(alphabet=" \t\n", max_size=4),
    st.text(alphabet="ABCDEFGHIJ abcdefghij0123456789-", min_size=1, max_size=20),
)

fields = st.fixed_dictionaries(
    {
        "field_name": st.sampled_from(FIELD_NAMES),
        "value": values,
        "source_text": st.just("FICTIONAL SAMPLE"),
        "confidence": st.sampled_from(("high", "medium", "low")),
    }
)


# Feature: document-upload, Property 4: Uncertain check
# **Validates: Requirements 6.3, 12.9**
@settings(max_examples=200, deadline=None)
@given(items=st.lists(fields, max_size=8))
def test_uncertain_flag_exactly_for_non_empty_low_confidence(items):
    expected = {
        f["field_name"]
        for f in items
        if f["value"].strip() != "" and f["confidence"] == "low"
    }

    flags = uncertain_flags(items)

    assert all(flag.code == "uncertain" for flag in flags)
    names = [flag.field_name for flag in flags]
    assert len(names) == len(set(names))
    assert set(names) == expected
