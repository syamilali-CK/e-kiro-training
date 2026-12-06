"""Unit tests for the three document checks (Req 12.3). Fictional data only."""

from app.services.document_checks import (
    missing_flags,
    mismatch_flags,
    run_checks,
    uncertain_flags,
)

NAME = "Ahmad Bin Test"
IC = "800101-01-0001"


def f(field_name, value, confidence="high"):
    return {"field_name": field_name, "value": value, "confidence": confidence}


def codes(flags):
    return [(x.field_name, x.code) for x in flags]


# Missing_Check
def test_missing_raises_flag_when_required_field_absent():
    flags = missing_flags("ic_copy", [f("full_name", NAME)])
    assert codes(flags) == [("ic_number", "missing")]


def test_missing_no_flag_when_all_required_present():
    fields = [f("full_name", NAME), f("ic_number", IC)]
    assert missing_flags("ic_copy", fields) == []


def test_missing_blank_value_counts_as_missing():
    flags = missing_flags("ic_copy", [f("full_name", "   "), f("ic_number", IC)])
    assert codes(flags) == [("full_name", "missing")]


def test_other_type_has_no_required_fields():
    assert missing_flags("other", []) == []
    assert run_checks("other", [], NAME, IC) == []


# Uncertain_Check
def test_uncertain_raises_flag_on_low_confidence():
    flags = uncertain_flags([f("full_name", NAME, "low")])
    assert codes(flags) == [("full_name", "uncertain")]


def test_uncertain_no_flag_on_high_confidence():
    assert uncertain_flags([f("full_name", NAME, "high")]) == []


# Mismatch_Check
def test_mismatch_raises_flag_on_different_name():
    flags = mismatch_flags([f("full_name", "Siti Binti Lain")], NAME, IC)
    assert codes(flags) == [("full_name", "mismatch")]


def test_mismatch_no_flag_on_identical_values():
    fields = [f("full_name", NAME), f("ic_number", IC)]
    assert mismatch_flags(fields, NAME, IC) == []


def test_name_differing_only_by_case_and_spacing_does_not_mismatch():
    assert mismatch_flags([f("full_name", "  AHMAD   bin  TEST ")], NAME, IC) == []


def test_ic_without_hyphens_does_not_mismatch():
    assert mismatch_flags([f("ic_number", "800101010001")], NAME, IC) == []


def test_ic_with_different_digits_mismatches():
    flags = mismatch_flags([f("ic_number", "800101-01-0002")], NAME, IC)
    assert codes(flags) == [("ic_number", "mismatch")]


# Combined
def test_field_with_both_uncertain_and_mismatch_gets_both_flags():
    fields = [f("full_name", "Siti Binti Lain", "low"), f("ic_number", IC)]
    flags = run_checks("ic_copy", fields, NAME, IC)
    assert codes(flags) == [("full_name", "uncertain"), ("full_name", "mismatch")]


def test_flag_messages_do_not_contain_values():
    flags = run_checks("ic_copy", [f("ic_number", "999999-99-9999", "low")], NAME, IC)
    assert flags
    assert all("999999" not in x.message for x in flags)
