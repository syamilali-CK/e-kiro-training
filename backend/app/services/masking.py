"""IC number masking for API output and logs (Req 7.3, 13.7)."""

import logging
import re

IC_PATTERN = re.compile(r"\d{6}-\d{2}-(\d{4})")
_REPLACEMENT = r"******-**-\1"


def mask_ic_number(ic_number: str) -> str:
    """Hide every digit of an IC number except the last four."""
    return IC_PATTERN.sub(_REPLACEMENT, ic_number)


class IcMaskingFilter(logging.Filter):
    """Replace IC-shaped text in log records with the masked form."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        masked = mask_ic_number(message)
        if masked != message:
            record.msg = masked
            record.args = None
        return True


def install_ic_masking_filter() -> None:
    """Attach the filter to the handlers of the root and uvicorn loggers.

    A filter on a logger does not apply to records from child loggers, so it
    is attached to handlers. Calling this twice adds nothing.
    """
    names = ("", "uvicorn", "uvicorn.error", "uvicorn.access")
    for name in names:
        for handler in logging.getLogger(name).handlers:
            if not any(isinstance(f, IcMaskingFilter) for f in handler.filters):
                handler.addFilter(IcMaskingFilter())
