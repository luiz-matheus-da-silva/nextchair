"""Where a title can be watched (FR-96)."""

from dataclasses import dataclass
from enum import StrEnum


class Way(StrEnum):
    # Part of a subscription, or free.
    STREAM = "stream"
    RENT = "rent"
    BUY = "buy"


@dataclass(frozen=True, slots=True)
class Offer:
    service: str
    way: Way
    logo: str | None = None
