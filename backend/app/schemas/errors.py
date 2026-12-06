"""Error response shapes (Design: HTTP API, Error Handling)."""

from pydantic import BaseModel


class FieldError(BaseModel):
    field: str
    message: str


class ValidationErrorResponse(BaseModel):
    errors: list[FieldError]


class MessageResponse(BaseModel):
    message: str


def field_path(loc: tuple) -> str:
    """Turn a Pydantic location into a path such as ``heirs[2].name``.

    The leading ``body`` segment is dropped.
    """
    parts = list(loc)
    if parts and parts[0] in ("body", "query", "path", "header", "cookie"):
        parts = parts[1:]
    path = ""
    for part in parts:
        if isinstance(part, int):
            path += f"[{part}]"
        else:
            path += f".{part}" if path else str(part)
    return path


def clean_message(message: str) -> str:
    """Drop Pydantic's 'Value error, ' prefix. Input values are never included."""
    prefix = "Value error, "
    return message[len(prefix):] if message.startswith(prefix) else message
