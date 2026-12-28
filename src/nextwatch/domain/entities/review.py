"""A user's review of one title (FR-33, FR-34)."""

from dataclasses import dataclass, field
from datetime import datetime

from nextwatch.domain.value_objects.ids import TitleId
from nextwatch.domain.value_objects.verdict import Verdict

MAX_TEXT = 1000
MAX_ASPECTS = 5
MAX_ASPECT = 40


def verdict_for(stars: int) -> Verdict:
    if stars >= 4:
        return Verdict.LIKED
    return Verdict.DISLIKED if stars <= 2 else Verdict.SEEN


def points(verdict: Verdict, stars: int | None) -> int:
    """How much an opinion counts, from -2 to +2.

    Stars are finer than a verdict. A later "I didn't like it" in the chat contradicts them, and
    then the newer verdict wins while the written review is kept.
    """
    if stars is not None and verdict in (Verdict.SEEN, verdict_for(stars)):
        return stars - 3
    return {Verdict.LIKED: 1, Verdict.DISLIKED: -1, Verdict.SEEN: 0}[verdict]


@dataclass(frozen=True, slots=True, kw_only=True)
class Review:
    title_id: TitleId
    stars: int
    text: str = ""
    # What the model read in the text (FR-35). Shown to the user, never treated as taste.
    praised: tuple[str, ...] = ()
    criticised: tuple[str, ...] = ()
    # When it was last saved; set by storage, so it says nothing about what was written.
    written_at: datetime | None = field(default=None, compare=False)

    def __post_init__(self) -> None:
        if not 1 <= self.stars <= 5:
            raise ValueError("stars must be from 1 to 5")
        if len(self.text) > MAX_TEXT:
            raise ValueError(f"a review has at most {MAX_TEXT} characters")
