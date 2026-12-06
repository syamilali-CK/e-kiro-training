"""Property test for case payload validation (fictional data only)."""

from datetime import date, timedelta

from hypothesis import given, settings
from hypothesis import strategies as st

from app.schemas.case import MAX_HEIRS, NAME_MAX_LENGTH, RELATIONSHIP_CODES, STATE_CODES
from app.services.case_validation import validate_case_payload

TODAY = date(2025, 6, 15)

fictional_names = st.text(
    alphabet=st.characters(min_codepoint=65, max_codepoint=90),
    min_size=1,
    max_size=NAME_MAX_LENGTH,
)
valid_ic = st.builds(
    lambda a, b, c: f"{a:06d}-{b:02d}-{c:04d}",
    st.integers(0, 999999),
    st.integers(0, 99),
    st.integers(0, 9999),
)
valid_dates = st.dates(min_value=date(1950, 1, 1), max_value=TODAY)
valid_heir = st.fixed_dictionaries(
    {"name": fictional_names, "relationship": st.sampled_from(RELATIONSHIP_CODES)}
)

bad_name = st.one_of(st.just(""), st.integers(NAME_MAX_LENGTH + 1, 400).map(lambda n: "A" * n))
bad_ic = st.sampled_from(
    ["", "123456-12-123", "1234561-12-1234", "123456-1212-1234", "123456789012",
     "abcdef-gh-ijkl", "123456-12-1234\n", " 123456-12-1234"]
)
future_date = st.integers(1, 3650).map(lambda n: TODAY + timedelta(days=n))
bad_choice = st.sampled_from(["", "not-a-code", "SPOUSE"])


@st.composite
def scenarios(draw):
    payload = {
        "deceased": {
            "full_name": draw(fictional_names),
            "ic_number": draw(valid_ic),
            "date_of_death": draw(valid_dates),
            "state": draw(st.sampled_from(STATE_CODES)),
        },
        "applicant_relationship": draw(st.sampled_from(RELATIONSHIP_CODES)),
        "heirs": draw(st.lists(valid_heir, min_size=1, max_size=5)),
    }
    expected: set[str] = set()

    if draw(st.booleans()):
        payload["deceased"]["full_name"] = draw(bad_name)
        expected.add("deceased.full_name")
    if draw(st.booleans()):
        payload["deceased"]["ic_number"] = draw(bad_ic)
        expected.add("deceased.ic_number")
    if draw(st.booleans()):
        payload["deceased"]["date_of_death"] = draw(future_date)
        expected.add("deceased.date_of_death")
    if draw(st.booleans()):
        if draw(st.booleans()):
            del payload["deceased"]["state"]
        else:
            payload["deceased"]["state"] = draw(bad_choice)
        expected.add("deceased.state")
    if draw(st.booleans()):
        if draw(st.booleans()):
            del payload["applicant_relationship"]
        else:
            payload["applicant_relationship"] = draw(bad_choice)
        expected.add("applicant_relationship")

    heirs_mode = draw(st.sampled_from(["ok", "ok", "empty", "too_many"]))
    if heirs_mode == "empty":
        payload["heirs"] = []
        expected.add("heirs")
    elif heirs_mode == "too_many":
        payload["heirs"] = draw(
            st.lists(valid_heir, min_size=MAX_HEIRS + 1, max_size=MAX_HEIRS + 3)
        )
        expected.add("heirs")
    else:
        for index, heir in enumerate(payload["heirs"]):
            if draw(st.booleans()):
                heir["name"] = draw(bad_name)
                expected.add(f"heirs[{index}].name")
            if draw(st.booleans()):
                if draw(st.booleans()):
                    del heir["relationship"]
                else:
                    heir["relationship"] = draw(bad_choice)
                expected.add(f"heirs[{index}].relationship")

    return payload, expected


# Feature: login-and-registration, Property 10: Case validation reports exactly the invalid fields
# **Validates: Requirements 9.2, 9.5, 9.7, 9.8, 10.5, 10.6, 10.7, 10.8, 11.2**
@settings(max_examples=200, deadline=None)
@given(scenario=scenarios())
def test_case_validation_reports_exactly_the_invalid_fields(scenario) -> None:
    payload, expected = scenario
    errors = validate_case_payload(payload, TODAY)
    fields = [e.field for e in errors]
    assert len(fields) == len(set(fields)), "more than one error for a field"
    assert set(fields) == expected
