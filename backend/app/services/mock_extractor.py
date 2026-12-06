"""Mock extractor: returns fields for a document from the Expected_Fields_File.

It reads only ``expected-fields.json``. It never opens the uploaded file,
never uses the network and never calls an OCR or AI service. It decides
nothing about a case and calculates no shares.
"""

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

EXPECTED_FILE_NAME = "expected-fields.json"
FIELD_NAMES = ("full_name", "ic_number", "date_of_death")
CONFIDENCE_LABELS = ("high", "medium", "low")


class ExtractionConfigError(Exception):
    """The Expected_Fields_File is missing, not valid JSON or has an invalid entry.

    The message never contains a file path or a field value, so it is safe to log.
    """


@dataclass(frozen=True)
class ExtractedField:
    field_name: str
    value: str
    source_text: str
    confidence: str


def _fail(reason: str) -> ExtractionConfigError:
    return ExtractionConfigError(f"Expected fields file is invalid: {reason}")


def _parse_field(entry: Any, doc_index: int, field_index: int) -> ExtractedField | None:
    where = f"documents[{doc_index}].fields[{field_index}]"
    if not isinstance(entry, dict):
        raise _fail(f"{where} is not an object")

    field_name = entry.get("field_name")
    if field_name not in FIELD_NAMES:
        raise _fail(f"{where} has an unknown field_name")

    value = entry.get("value", "")
    source_text = entry.get("source_text", "")
    confidence = entry.get("confidence")
    if not isinstance(value, str) or not isinstance(source_text, str):
        raise _fail(f"{where} value and source_text must be text")
    if confidence is not None and confidence not in CONFIDENCE_LABELS:
        raise _fail(f"{where} has an unknown confidence")

    if not value.strip():
        # Empty value: dropped, so the Missing_Check flags it.
        return None
    if not source_text.strip():
        raise _fail(f"{where} has a value without source_text")
    if confidence is None:
        raise _fail(f"{where} has a value without confidence")
    return ExtractedField(field_name, value, source_text, confidence)


def load_expected(path: str | os.PathLike[str]) -> dict[str, list[ExtractedField]]:
    """Read and validate the file. Returns fields keyed by lower-cased file name."""
    try:
        raw = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ExtractionConfigError("Expected fields file cannot be read") from exc
    try:
        data = json.loads(raw)
    except ValueError as exc:
        raise ExtractionConfigError("Expected fields file is not valid JSON") from exc

    if not isinstance(data, dict) or not isinstance(data.get("documents"), list):
        raise _fail("top level must be an object with a documents list")

    result: dict[str, list[ExtractedField]] = {}
    for doc_index, doc in enumerate(data["documents"]):
        if not isinstance(doc, dict):
            raise _fail(f"documents[{doc_index}] is not an object")
        file_name = doc.get("file_name")
        if not isinstance(file_name, str) or not file_name.strip():
            raise _fail(f"documents[{doc_index}] has no file_name")
        fields_raw = doc.get("fields")
        if not isinstance(fields_raw, list):
            raise _fail(f"documents[{doc_index}] has no fields list")

        key = file_name.casefold()
        if key in result:
            raise _fail(f"documents[{doc_index}] repeats a file_name")

        fields = [
            parsed
            for field_index, entry in enumerate(fields_raw)
            if (parsed := _parse_field(entry, doc_index, field_index)) is not None
        ]
        result[key] = fields
    return result


def _expected_path() -> Path:
    directory = (os.environ.get("SAMPLE_DATA_DIR") or "").strip()
    if not directory:
        raise ExtractionConfigError("SAMPLE_DATA_DIR is not set")
    return Path(directory) / EXPECTED_FILE_NAME


def extract(filename: str, path: str | os.PathLike[str] | None = None) -> list[ExtractedField]:
    """Return the fields for ``filename`` (matched without case), or [] if unknown.

    Only the file name is used. The uploaded bytes are never read.
    """
    expected = load_expected(path if path is not None else _expected_path())
    return list(expected.get(filename.casefold(), []))
