"""Pure upload validator (Req 2.1-2.8).

No database or request objects. The client content type is never an input.
"""

from dataclasses import dataclass
from typing import Protocol

ALLOWED_EXTENSIONS = frozenset({".pdf", ".jpg", ".jpeg", ".png", ".txt"})
MAX_FILE_SIZE = 5 * 1024 * 1024

MSG_TYPE = "This file type is not accepted. Upload a PDF, JPG, PNG or TXT file."
MSG_CONTENT = (
    "The file content does not match its type. "
    "Upload a valid PDF, JPG, PNG or TXT file."
)
MSG_TOO_LARGE = "The file is larger than 5 MB. Upload a smaller file."
MSG_EMPTY = "The file is empty."

_PDF_SIGNATURE = b"%PDF-"
_JPEG_SIGNATURE = b"\xff\xd8\xff"
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

_CHUNK_SIZE = 64 * 1024


@dataclass(frozen=True)
class UploadError:
    status: int
    message: str


class _Readable(Protocol):
    def read(self, size: int = -1, /) -> bytes: ...


def extension_of(filename: str) -> str:
    """Lower-cased extension including the dot, or "" when there is none."""
    name = filename.replace("\\", "/").rsplit("/", 1)[-1]
    dot = name.rfind(".")
    if dot < 0:
        return ""
    return name[dot:].lower()


def _content_matches(extension: str, data: bytes) -> bool:
    if extension == ".pdf":
        return data.startswith(_PDF_SIGNATURE)
    if extension in (".jpg", ".jpeg"):
        return data.startswith(_JPEG_SIGNATURE)
    if extension == ".png":
        return data.startswith(_PNG_SIGNATURE)
    if extension == ".txt":
        if b"\x00" in data:
            return False
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            return False
        return True
    return False


def validate_upload(filename: str, data: bytes) -> UploadError | None:
    """Return None when the file is acceptable, else the error to send.

    Order: extension (415), size over limit (413), empty (422), content (415).
    """
    extension = extension_of(filename)
    if extension not in ALLOWED_EXTENSIONS:
        return UploadError(415, MSG_TYPE)
    if len(data) > MAX_FILE_SIZE:
        return UploadError(413, MSG_TOO_LARGE)
    if len(data) == 0:
        return UploadError(422, MSG_EMPTY)
    if not _content_matches(extension, data):
        return UploadError(415, MSG_CONTENT)
    return None


def read_limited(stream: _Readable, limit: int) -> bytes:
    """Read in chunks and stop once ``limit + 1`` bytes are held.

    A result longer than ``limit`` means the source was too large; the rest of
    the stream is never read.
    """
    stop_at = limit + 1
    parts: list[bytes] = []
    total = 0
    while total < stop_at:
        chunk = stream.read(min(_CHUNK_SIZE, stop_at - total))
        if not chunk:
            break
        parts.append(chunk)
        total += len(chunk)
    return b"".join(parts)
