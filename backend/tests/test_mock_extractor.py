"""Unit tests for the mock extractor. Fictional data only."""

import json
import os
import socket
from pathlib import Path

import pytest

from app.services import mock_extractor
from app.services.mock_extractor import ExtractionConfigError, extract, load_expected


def _field(name="full_name", value="ALI BIN FIKTIF", source="Name: ALI BIN FIKTIF", conf="high"):
    entry = {"field_name": name, "value": value, "source_text": source}
    if conf is not None:
        entry["confidence"] = conf
    return entry


def _write(tmp_path: Path, fields, file_name="Sample-Doc-01.txt") -> Path:
    path = tmp_path / "expected-fields.json"
    path.write_text(
        json.dumps({"documents": [{"file_name": file_name, "fields": fields}]}),
        encoding="utf-8",
    )
    return path


def test_match_ignores_case(tmp_path):
    path = _write(tmp_path, [_field()])
    for name in ("Sample-Doc-01.txt", "sample-doc-01.TXT", "SAMPLE-DOC-01.txt"):
        fields = extract(name, path)
        assert len(fields) == 1
        assert fields[0].field_name == "full_name"
        assert fields[0].value == "ALI BIN FIKTIF"
        assert fields[0].source_text == "Name: ALI BIN FIKTIF"
        assert fields[0].confidence == "high"


def test_unknown_file_name_returns_no_fields(tmp_path):
    path = _write(tmp_path, [_field()])
    assert extract("other.txt", path) == []


def test_empty_value_is_dropped(tmp_path):
    path = _write(tmp_path, [_field(value="", source=""), _field("ic_number", "000101-01-0001", "IC: 000101-01-0001")])
    assert [f.field_name for f in extract("sample-doc-01.txt", path)] == ["ic_number"]


def test_value_without_source_text_is_rejected(tmp_path):
    path = _write(tmp_path, [_field(source="  ")])
    with pytest.raises(ExtractionConfigError):
        load_expected(path)


def test_bad_confidence_label_is_rejected(tmp_path):
    path = _write(tmp_path, [_field(conf="certain")])
    with pytest.raises(ExtractionConfigError):
        extract("sample-doc-01.txt", path)


def test_missing_file_is_rejected(tmp_path):
    with pytest.raises(ExtractionConfigError):
        load_expected(tmp_path / "does-not-exist.json")


def test_invalid_json_is_rejected(tmp_path):
    path = tmp_path / "expected-fields.json"
    path.write_text("{ not json", encoding="utf-8")
    with pytest.raises(ExtractionConfigError):
        load_expected(path)


def test_no_socket_is_opened(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("network access is not allowed")

    monkeypatch.setattr(socket, "socket", fail)
    path = _write(tmp_path, [_field()])
    assert len(extract("sample-doc-01.txt", path)) == 1
    assert extract("unknown.txt", path) == []


def test_real_sample_file_loads_and_matches():
    directory = os.environ.get("SAMPLE_DATA_DIR")
    assert directory, "SAMPLE_DATA_DIR must be set"
    real = Path(directory) / mock_extractor.EXPECTED_FILE_NAME
    assert real.is_file(), "sample-data/expected-fields.json is missing"

    expected = load_expected(real)
    assert expected
    fields = extract("SAMPLE-DEATH-CERTIFICATE-01.TXT")
    assert {f.field_name for f in fields} == {"full_name", "ic_number", "date_of_death"}
    assert all(f.source_text.strip() and f.confidence in mock_extractor.CONFIDENCE_LABELS for f in fields)
