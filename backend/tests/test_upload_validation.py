"""Unit tests for the upload validator (Req 12.1, 2.8). Fictional data only."""

import io

import pytest

from app.services.upload_validation import (
    MAX_FILE_SIZE,
    MSG_CONTENT,
    MSG_EMPTY,
    MSG_TOO_LARGE,
    MSG_TYPE,
    read_limited,
    validate_upload,
)

PDF = b"%PDF-1.4\nfictional"
JPEG = b"\xff\xd8\xff\xe0fictional"
PNG = b"\x89PNG\r\n\x1a\nfictional"
TXT = b"Fictional sample text"


@pytest.mark.parametrize(
    "filename,data",
    [
        ("a.pdf", PDF),
        ("a.jpg", JPEG),
        ("a.jpeg", JPEG),
        ("a.png", PNG),
        ("a.txt", TXT),
    ],
)
def test_each_allowed_type_is_accepted(filename, data):
    assert validate_upload(filename, data) is None


def test_unsupported_extension_rejected():
    error = validate_upload("a.exe", PDF)
    assert error is not None
    assert (error.status, error.message) == (415, MSG_TYPE)


def test_exactly_5_mb_accepted():
    data = PDF + b"a" * (MAX_FILE_SIZE - len(PDF))
    assert len(data) == MAX_FILE_SIZE
    assert validate_upload("a.pdf", data) is None


def test_5_mb_plus_one_byte_rejected():
    data = PDF + b"a" * (MAX_FILE_SIZE + 1 - len(PDF))
    error = validate_upload("a.pdf", data)
    assert error is not None
    assert (error.status, error.message) == (413, MSG_TOO_LARGE)


def test_empty_file_rejected():
    error = validate_upload("a.pdf", b"")
    assert error is not None
    assert (error.status, error.message) == (422, MSG_EMPTY)


def test_png_content_with_pdf_name_rejected():
    error = validate_upload("a.pdf", PNG)
    assert error is not None
    assert (error.status, error.message) == (415, MSG_CONTENT)


def test_upper_case_extension_accepted():
    assert validate_upload("PHOTO.JPG", JPEG) is None


class _CountingStream:
    def __init__(self, total: int):
        self.remaining = total
        self.served = 0

    def read(self, size: int = -1, /) -> bytes:
        size = self.remaining if size < 0 else min(size, self.remaining)
        self.remaining -= size
        self.served += size
        return b"x" * size


def test_read_limited_stops_after_limit_plus_one():
    stream = _CountingStream(1_000_000)
    result = read_limited(stream, 100)
    assert len(result) == 101
    assert stream.served == 101


def test_read_limited_returns_all_when_under_limit():
    assert read_limited(io.BytesIO(b"abc"), 100) == b"abc"
