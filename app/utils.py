import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def safe_next(value: str | None, default: str = "/") -> str:
    """只允許站內相對路徑，避免 open redirect。"""
    if not value or not value.startswith("/") or value.startswith("//"):
        return default
    return value


def to_int(value, default: int | None = None) -> int | None:
    if value is None:
        return default
    text = str(value).strip().replace(",", "")
    if not text:
        return default
    try:
        return int(float(text))
    except (TypeError, ValueError):
        return default


def digits_only(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def is_valid_email(value: str) -> bool:
    return bool(EMAIL_RE.match(value or ""))
