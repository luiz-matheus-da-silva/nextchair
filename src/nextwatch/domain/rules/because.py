"""Rows of what resembles titles the user rated well (FR-104). Pure."""

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from random import Random

from nextwatch.domain.entities.title import Title
from nextwatch.domain.rules.similar import Similarity
from nextwatch.domain.value_objects.ids import TitleId

MAX_ROWS = 5
ROW_SIZE = 12
# A row with fewer than this says too little to be worth its place.
ROW_MINIMUM = 4
# Stars from which a title is worth recommending from.
LIKED_FROM = 4
# How close another liked title must be for one row to stand for both, as sequels are.
SAME_GROUP = 6


@dataclass(frozen=True, slots=True)
class Because:
    title: Title
    stars: int
    similar: tuple[Title, ...]


def because_rows(
    rated: Mapping[Title, int],
    similarity: Similarity,
    unwanted: Collection[TitleId],
    chance: Random,
) -> tuple[Because, ...]:
    """A different draw of liked titles at each call. `unwanted` are never suggested."""
    liked = sorted((t for t, stars in rated.items() if stars >= LIKED_FROM), key=lambda t: t.id)
    chance.shuffle(liked)
    shown = set(unwanted)
    covered: set[TitleId] = set()
    rows: list[Because] = []
    for title in liked:
        if len(rows) == MAX_ROWS:
            break
        if title.id in covered:
            continue
        found = similarity.closest(title, ROW_SIZE, shown)
        if len(found) < ROW_MINIMUM:
            continue
        rows.append(Because(title, rated[title], tuple(found)))
        shown.update(t.id for t in found)
        covered.update(t.id for t in similarity.closest(title, SAME_GROUP))
    return tuple(rows)
