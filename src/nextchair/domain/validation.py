"""Checks shared by entities and value objects."""

from datetime import datetime

from nextchair.domain.errors import ValidationFailed


def require_aware(moment: datetime) -> None:
    # A time without a zone would be read in the server's zone (FR-13).
    if moment.utcoffset() is None:
        raise ValidationFailed("a date-time needs a time zone")


def require_text(value: str, field: str) -> None:
    if not value.strip():
        raise ValidationFailed(f"{field} cannot be blank")
