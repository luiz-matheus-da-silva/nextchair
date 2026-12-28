"""What someone else wrote about a title. Shown, never mixed with the user's own (FR-95)."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class PublicReview:
    author: str
    text: str
    # Out of 10, when the author gave one.
    score: float | None
    written: str
    url: str
