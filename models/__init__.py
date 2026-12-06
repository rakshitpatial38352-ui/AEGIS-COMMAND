"""Shared exceptions and validation helpers for backend models."""

import re
from datetime import datetime


class AppValidationError(Exception):
    """Raised when user input fails validation."""


class ConflictError(Exception):
    """Raised when a duplicate or conflicting record exists."""


class NotFoundError(Exception):
    """Raised when a requested entity does not exist."""


def require_str(data: dict, key: str, label: str, max_len: int = 255) -> str:
    """Validate and return a stripped non-empty string field."""
    val = str(data.get(key) or "").strip()
    if not val:
        raise AppValidationError(f"{label} is required.")
    if len(val) > max_len:
        raise AppValidationError(f"{label} must be at most {max_len} characters.")
    return val


def optional_str(data: dict, key: str, max_len: int = 255):
    """Validate and return a stripped string or None."""
    raw = data.get(key)
    if raw is None:
        return None
    val = str(raw).strip()
    if not val:
        return None
    if len(val) > max_len:
        raise AppValidationError(f"{key} must be at most {max_len} characters.")
    return val


def require_enum(data: dict, key: str, label: str, allowed: tuple, default=None) -> str:
    """Validate a value against an allowed tuple of options."""
    val = (data.get(key) or default or "").strip() if isinstance(data.get(key), str) or default else data.get(key)
    if val not in allowed:
        raise AppValidationError(f"Invalid {label}. Allowed values: {', '.join(allowed)}.")
    return val


def parse_date(val, label: str, required: bool = True):
    """Validate YYYY-MM-DD date strings."""
    if val is None or str(val).strip() == "":
        if required:
            raise AppValidationError(f"{label} is required.")
        return None
    text = str(val).strip()
    try:
        datetime.strptime(text, "%Y-%m-%d")
        return text
    except ValueError as exc:
        raise AppValidationError(f"{label} must be a valid date (YYYY-MM-DD).") from exc


def validate_email(email: str) -> str:
    """Basic email format validation."""
    pattern = r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$"
    if not re.match(pattern, email):
        raise AppValidationError("Please enter a valid email address.")
    return email


def serialize_row(row: dict) -> dict:
    """Convert date/datetime objects in a dict row into ISO strings for JSON."""
    if not row:
        return row
    out = {}
    for k, v in row.items():
        if hasattr(v, "isoformat"):
            out[k] = v.isoformat()
        else:
            out[k] = v
    return out


def serialize_rows(rows: list) -> list:
    """Convert list of DB row dicts to JSON-serializable dicts."""
    return [serialize_row(r) for r in rows]
