"""Property test for the Missing_Check (document-upload, Property 3).

Synthetic, fictional data only.
"""

from hypothesis import given, settings
from hypothesis import strategies as st

from app.services.document_checks import REQUIRED, missing_flags

FIELD_NAMES = ["full_name", "ic_number", "date_of_death"]

# Values are either empty/white space only or fictional text with content.
_blank = st.text(alphabet=[" ", "\t", "\n", "\u00a0", "\u3000"], max_size=5)
_content = st.text(
    alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"), max_codepoint=0x24F),
    min_size=1,
    max_size=20,
).map(lambda s: f"FICTIONAL {s}")
_value = st.one_of(_blank, _content)

_field = st.fixed_dictionaries(
    {
        "field_name": st.sampled_from(FIELD_NAMES),
        "value": _value,
        "source_text": st.just("FICTIONAL SAMPLE source"),
        "confidence": st.sampled_from(["high", "medium", "low"]),
    }
)


# Feature: document-upload, Property 3: Missing check
# **Validates: Requirements 6.2, 12.9**
@settings(max_examples=100)
@given(
    document_type=st.sampled_from(sorted(REQUIRED)),
    fields=st.lists(_field, max_size=8),
)
def test_missing_flags_exactly_for_required_fields_without_usable_value(
    document_type, fields
):
    flags = missing_flags(document_type, fields)

    usable = {f["field_name"] for f in fields if f["value"].strip() != ""}
    expected = {name for name in REQUIRED[document_type] if name not in usable}

    assert all(f.code == "missing" for f in flags)
    assert [f.field_name for f in flags] == sorted(
        expected, key=REQUIRED[document_type].index
    )
    assert len({f.field_name for f in flags}) == len(flags)
