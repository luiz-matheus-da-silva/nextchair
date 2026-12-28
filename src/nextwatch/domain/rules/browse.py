"""Searching, ordering and paging the catalogue (FR-60, FR-99). Pure."""

from collections.abc import Collection
from dataclasses import dataclass
from enum import StrEnum

from nextwatch.domain.entities.title import Kind, Title
from nextwatch.domain.value_objects.ids import TitleId

# Below this a score says more about who happened to vote than about the title.
VOTES_NEEDED = 50


class Sort(StrEnum):
    POPULAR = "popular"
    SCORE = "score"
    NEWEST = "newest"
    NAME = "name"


@dataclass(frozen=True, slots=True, kw_only=True)
class Filters:
    # Already normalised by the caller, like the names it is compared with.
    query: str = ""
    kind: Kind | None = None
    genre: str | None = None
    decade: int | None = None
    # A service key (FR-97).
    service: str | None = None
    language: str | None = None
    min_score: int | None = None
    sort: Sort = Sort.POPULAR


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
        and (filters.service is None or filters.service in title.services)
        and (filters.language is None or title.original_language == filters.language)
        and (filters.min_score is None or trusted_score(title) >= filters.min_score)
    ]
    # The sorts are stable, so equals stay in the order of the catalogue.
    if filters.sort is Sort.SCORE:
        found.sort(key=trusted_score, reverse=True)
    elif filters.sort is Sort.NEWEST:
        found.sort(key=lambda t: t.year, reverse=True)
    elif filters.sort is Sort.NAME:
        found.sort(key=lambda t: t.name.casefold())
    start = next((i + 1 for i, t in enumerate(found) if t.id == cursor), 0)
    page = tuple(found[start : start + limit])
    more = start + limit < len(found)
    return Page(page, page[-1].id if more else None, len(found))


def trusted_score(title: Title) -> float:
    return title.score if title.score is not None and title.votes >= VOTES_NEEDED else 0.0
