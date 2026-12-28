"""Searching and paging the catalogue (FR-60). Pure."""

from collections.abc import Collection
from dataclasses import dataclass

from nextwatch.domain.entities.title import Kind, Title
from nextwatch.domain.value_objects.ids import TitleId


@dataclass(frozen=True, slots=True, kw_only=True)
class Filters:
    # Already normalised by the caller, like the names it is compared with.
    query: str = ""
    kind: Kind | None = None
    genre: str | None = None
    decade: int | None = None


@dataclass(frozen=True, slots=True)
class Page:
    titles: tuple[Title, ...]
    next_cursor: TitleId | None
    total: int


def browse(
    catalogue: Collection[tuple[str, Title]],
    filters: Filters,
    cursor: str | None,
    limit: int,
) -> Page:
    """`catalogue` pairs each title with its normalised names, best known first.

    The cursor is the last title of the previous page, so a page starts after it even if the
    catalogue gained titles in between.
    """
    found = [
        title
        for name, title in catalogue
        if filters.query in name
        and (filters.kind is None or title.kind is filters.kind)
        and (filters.genre is None or filters.genre in title.genres)
        and (filters.decade is None or title.year // 10 * 10 == filters.decade)
    ]
    start = next((i + 1 for i, t in enumerate(found) if t.id == cursor), 0)
    page = tuple(found[start : start + limit])
    more = start + limit < len(found)
    return Page(page, page[-1].id if more else None, len(found))
