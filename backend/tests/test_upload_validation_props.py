"""Property test for the upload validator (fictional data only).

Feature: document-upload, Property 1: Upload acceptance
Validates: Requirements 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 12.8
"""

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from app.services.upload_validation import MAX_FILE_SIZE, validate_upload

LIMIT = 5_242_880
PDF = b"%PDF-"
JPEG = b"\xff\xd8\xff"
PNG = b"\x89PNG\r\n\x1a\n"

SIGNATURES = {".pdf": PDF, ".jpg": JPEG, ".jpeg": JPEG, ".png": PNG}
ALLOWED = [".pdf", ".jpg", ".jpeg", ".png", ".txt"]
BAD_EXTENSIONS = [".exe", ".gif", ".docx", ".pdfx", ".tx", ".html", ""]

SETTINGS = settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow, HealthCheck.data_too_large],
)

stems = st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789-_", min_size=1, max_size=12)


@st.composite
def cased_extension(draw, extension):
    """Random upper/lower casing of an extension such as '.pdf'."""
    return "." + "".join(
        draw(st.sampled_from([c.lower(), c.upper()])) for c in extension[1:]
    )


def expected(filename_ext: str, data: bytes):
    """Independent oracle for the property. Returns None or a status code."""
    ext = filename_ext.lower()
    if ext not in ALLOWED:
        return 415
    if len(data) > LIMIT:
        return 413
    if len(data) == 0:
        return 422
    if ext == ".txt":
        if b"\x00" in data:
            return 415
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            return 415
        return None
    return None if data.startswith(SIGNATURES[ext]) else 415


def padded(signature: bytes, size: int) -> bytes:
    return signature + b"a" * (size - len(signature))


small_tails = st.binary(max_size=200)
boundary_sizes = st.sampled_from([LIMIT - 1, LIMIT, LIMIT + 1])
text_bytes = st.text(
    alphabet=st.characters(blacklist_characters="\x00", blacklist_categories=("Cs",)),
    min_size=1,
    max_size=100,
).map(lambda s: s.encode("utf-8"))


def test_limit_matches_spec():
    assert MAX_FILE_SIZE == LIMIT


@SETTINGS
@given(stem=stems, ext=st.sampled_from(ALLOWED), data=st.data())
def test_valid_content_is_accepted_for_any_extension_case(stem, ext, data):
    # Feature: document-upload, Property 1: Upload acceptance
    cased = data.draw(cased_extension(ext))
    if ext == ".txt":
        content = data.draw(text_bytes)
    else:
        content = SIGNATURES[ext] + data.draw(small_tails)
    assert validate_upload(stem + cased, content) is None


@SETTINGS
@given(stem=stems, ext=st.sampled_from(ALLOWED), content=st.binary(max_size=300))
def test_arbitrary_bytes_match_oracle(stem, ext, content):
    # Feature: document-upload, Property 1: Upload acceptance
    result = validate_upload(stem + ext, content)
    want = expected(ext, content)
    assert (None if result is None else result.status) == want


@SETTINGS
@given(
    stem=stems,
    ext=st.sampled_from([".pdf", ".jpg", ".jpeg", ".png"]),
    wrong=st.sampled_from([PDF, JPEG, PNG, b"GIF89a", b"PK\x03\x04", b"text"]),
    tail=small_tails,
)
def test_wrong_signature_is_rejected_with_415(stem, ext, wrong, tail):
    # Feature: document-upload, Property 1: Upload acceptance
    content = wrong + tail
    result = validate_upload(stem + ext, content)
    if content.startswith(SIGNATURES[ext]):
        assert result is None
    else:
        assert result is not None and result.status == 415


@SETTINGS
@given(
    stem=stems,
    content=st.one_of(
        st.just(b"\xff\xfe\xfa"),
        st.binary(max_size=50).map(lambda b: b + b"\x00"),
    ),
)
def test_txt_with_nul_or_invalid_utf8_is_rejected(stem, content):
    # Feature: document-upload, Property 1: Upload acceptance
    result = validate_upload(stem + ".txt", content)
    assert result is not None and result.status == 415


@SETTINGS
@given(stem=stems, ext=st.sampled_from(ALLOWED), data=st.data())
def test_empty_file_is_422_for_any_extension_case(stem, ext, data):
    # Feature: document-upload, Property 1: Upload acceptance
    cased = data.draw(cased_extension(ext))
    result = validate_upload(stem + cased, b"")
    assert result is not None and result.status == 422


@SETTINGS
@given(stem=stems, ext=st.sampled_from(BAD_EXTENSIONS), content=st.binary(max_size=100))
def test_disallowed_extension_is_415(stem, ext, content):
    # Feature: document-upload, Property 1: Upload acceptance
    result = validate_upload(stem + ext, content)
    assert result is not None and result.status == 415


@SETTINGS
@given(
    stem=stems,
    ext=st.sampled_from([".pdf", ".jpg", ".jpeg", ".png", ".txt"]),
    size=boundary_sizes,
    data=st.data(),
)
def test_five_mb_boundary(stem, ext, size, data):
    # Feature: document-upload, Property 1: Upload acceptance
    cased = data.draw(cased_extension(ext))
    content = padded(SIGNATURES.get(ext, b""), size)
    result = validate_upload(stem + cased, content)
    if size <= LIMIT:
        assert result is None
    else:
        assert result is not None and result.status == 413


@SETTINGS
@given(stem=stems, ext=st.sampled_from([".pdf", ".png", ".jpg"]), size=boundary_sizes)
def test_oversized_wrong_content_is_413_not_415(stem, ext, size):
    # Feature: document-upload, Property 1: Upload acceptance
    result = validate_upload(stem + ext, b"z" * size)
    assert result is not None
    assert result.status == (413 if size > LIMIT else 415)
