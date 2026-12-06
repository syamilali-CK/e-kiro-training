"""Pure document checks (Req 6.1-6.12).

Three checks (missing, uncertain, mismatch) over the fields a document returned.
No database, no request objects, no case status, no share calculation. Flag
messages are fixed text and never contain a value or an IC number.
"""

import re
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

REQUIRED: dict[str, tuple[str, ...]] = {
    "death_certificate": ("full_name", "ic_number", "date_of_death"),
    "ic_copy": ("full_name", "ic_number"),
    "other": (),
}

FIELD_ORDER: tuple[str, ...] = ("full_name", "ic_number", "date_of_death")
CODE_ORDER: tuple[str, ...] = ("missing", "uncertain", "mismatch")

FIELD_LABELS: dict[str, str] = {
    "full_name": "Full name",
    "ic_number": "IC number",
    "date_of_death": "Date of death",
}

_MESSAGES: dict[str, str] = {
    "missing": "{label} was not found in this document.",
    "uncertain": "{label} was read with low confidence. Check it against the document.",
    "mismatch": "{label} does not match the registered case.",
}

_WHITESPACE_AND_HYPHEN = re.compile(r"[-\s]+")


@dataclass(frozen=True)
class CheckFlag:
    field_name: str
    code: str
    message: str


def normalise_name(s: str) -> str:
    """NFKC, casefold, collapse white space runs, trim (Req 6.5)."""
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


def normalise_ic(s: str) -> str:
    """Remove hyphens and all white space (Req 6.6)."""
    return _WHITESPACE_AND_HYPHEN.sub("", s)


def _get(field: Any, key: str) -> Any:
    if isinstance(field, Mapping):
        return field.get(key)
    return getattr(field, key, None)


def _value(field: Any) -> str:
    v = _get(field, "value")
    return v if isinstance(v, str) else ""


def _has_value(field: Any) -> bool:
    return _value(field).strip() != ""


def _flag(field_name: str, code: str) -> CheckFlag:
    label = FIELD_LABELS.get(field_name, field_name)
    return CheckFlag(field_name, code, _MESSAGES[code].format(label=label))


def _usable_names(fields: Iterable[Any]) -> set[str]:
    return {_get(f, "field_name") for f in fields if _has_value(f)}


def missing_flags(document_type: str, fields: Iterable[Any]) -> list[CheckFlag]:
    present = _usable_names(list(fields))
    return [
        _flag(name, "missing")
        for name in REQUIRED.get(document_type, ())
        if name not in present
    ]


def uncertain_flags(fields: Iterable[Any]) -> list[CheckFlag]:
    names = {
        _get(f, "field_name")
        for f in fields
        if _has_value(f) and _get(f, "confidence") == "low"
    }
    return [_flag(name, "uncertain") for name in sorted(names, key=_field_rank)]


def mismatch_flags(
    fields: Iterable[Any], registered_name: str, registered_ic: str
) -> list[CheckFlag]:
    expected = {
        "full_name": normalise_name(registered_name),
        "ic_number": normalise_ic(registered_ic),
    }
    normalisers = {"full_name": normalise_name, "ic_number": normalise_ic}
    mismatched: set[str] = set()
    for f in fields:
        name = _get(f, "field_name")
        if name in normalisers and _has_value(f):
            if normalisers[name](_value(f)) != expected[name]:
                mismatched.add(name)
    return [_flag(name, "mismatch") for name in sorted(mismatched, key=_field_rank)]


def _field_rank(name: str) -> int:
    return FIELD_ORDER.index(name) if name in FIELD_ORDER else len(FIELD_ORDER)


def run_checks(
    document_type: str,
    fields: Iterable[Any],
    registered_name: str,
    registered_ic: str,
) -> list[CheckFlag]:
    """Union of the three checks, sorted by field then code, without duplicates."""
    items = list(fields)
    flags = (
        missing_flags(document_type, items)
        + uncertain_flags(items)
        + mismatch_flags(items, registered_name, registered_ic)
    )
    unique = {(f.field_name, f.code): f for f in flags}
    return sorted(
        unique.values(),
        key=lambda f: (_field_rank(f.field_name), CODE_ORDER.index(f.code)),
    )
