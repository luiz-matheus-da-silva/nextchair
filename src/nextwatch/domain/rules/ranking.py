"""Which titles may be recommended, best first (FR-20, FR-21, FR-24). Pure."""

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, replace

from nextwatch.domain.entities.taste import Taste
from nextwatch.domain.entities.title import Title
from nextwatch.domain.rules.similar import Similarity
from nextwatch.domain.value_objects.ids import TitleId
from nextwatch.domain.value_objects.wishes import Wishes

MAX_CANDIDATES = 20
# Above this, a title is about as well known as it gets.
POPULARITY_SCALE = 150
# One wanted genre is worth 3.
MAX_AFFINITY = 2.5
# What the closest title in meaning gains over the furthest; chosen by measuring (NFR-11).
MEANING = 4.0


@dataclass(frozen=True, slots=True)
class Ranked:
    titles: tuple[Title, ...]
    # The wish that had to be dropped to find anything, to be said to the user.
    relaxed: str | None = None


def rank(
    catalogue: Collection[Title],
    wishes: Wishes,
    taste: Taste,
    excluded: Collection[TitleId] = (),
    affinity: Mapping[TitleId, float] | None = None,
    closeness: Mapping[TitleId, float] | None = None,
    meaning_weight: float = MEANING,
) -> Ranked:
    by_id: Mapping[TitleId, Title] = {t.id: t for t in catalogue}
    reference = by_id.get(wishes.like_title) if wishes.like_title else None
    likeness = Similarity(tuple(catalogue)) if reference else None
    excluded = set(excluded) | ({reference.id} if reference else set())
    # Each step gives up one more wish. Exclusions are never given up.
    attempts: list[tuple[str | None, Wishes]] = [(None, wishes)]
    for label, dropped in (
        ("the period", {"year_from": None, "year_to": None}),
        ("the people", {"people": frozenset()}),
        ("the genres", {"genres": frozenset()}),
        ("the service", {"services": frozenset()}),
        ("the language", {"original_language": None}),
    ):
        looser = replace(attempts[-1][1], **dropped)
        if looser != attempts[-1][1]:
            attempts.append((label, looser))
    for relaxed, attempt in attempts:
        fitting = [t for t in _fitting(catalogue, attempt, taste) if t.id not in excluded]
        if fitting:
            liked = affinity or {}
            meant = _spread(closeness or {}, fitting)
            fitting.sort(
                key=lambda t: (
                    -score(t, attempt, taste)
                    - (likeness.score(reference, t) if likeness and reference else 0)
                    - _bounded(liked.get(t.id, 0))
                    - meaning_weight * meant.get(t.id, 0.0),
                    t.name,
                )
            )
            return Ranked(tuple(fitting[:MAX_CANDIDATES]), relaxed)
    return Ranked(())


def _spread(closeness: Mapping[TitleId, float], fitting: Iterable[Title]) -> dict[TitleId, float]:
    """Similarities stretched to 0 to 1 among the titles that fit.

    Raw cosine values sit in a narrow band that differs between models, so they cannot be added to
    points as they are. A title without a vector gains nothing (FR-106).
    """
    known = {t.id: closeness[t.id] for t in fitting if t.id in closeness}
    if not known:
        return {}
    lowest, width = min(known.values()), max(known.values()) - min(known.values())
    return {i: (value - lowest) / width if width else 0.0 for i, value in known.items()}


def _bounded(affinity: float) -> float:
    """What past reviews say may reorder candidates, but not outweigh what is asked for now."""
    return max(-MAX_AFFINITY, min(affinity, MAX_AFFINITY))


def _fitting(catalogue: Iterable[Title], wishes: Wishes, taste: Taste) -> Iterable[Title]:
    # Asking for a genre today outranks having said one avoids it.
    unwanted = wishes.not_genres | (taste.avoided_genres - wishes.genres)
    kind = wishes.kind or taste.kind_preference
    for title in catalogue:
        if kind and title.kind is not kind:
            continue
        if title.genres & unwanted:
            continue
        if wishes.genres and not title.genres & wishes.genres:
            continue
        if wishes.year_from and title.year < wishes.year_from:
            continue
        if wishes.year_to and title.year > wishes.year_to:
            continue
        if wishes.services and not title.services & wishes.services:
            continue
        if wishes.people and not title.person_ids & wishes.people:
            continue
        if wishes.original_language and title.original_language != wishes.original_language:
            continue
        yield title


def score(title: Title, wishes: Wishes, taste: Taste) -> float:
    points = 3.0 * len(title.genres & wishes.genres)
    # A subject asked for says more than a genre, but a title may simply not be tagged with it.
    points += 4.0 * len(_about(title, wishes.topics))
    points += 2.0 * len(title.genres & taste.liked_genres)
    points += 2.0 * len(title.person_ids & taste.liked_people)
    return points + min(title.popularity / POPULARITY_SCALE, 1.0)


def _about(title: Title, topics: Iterable[str]) -> list[str]:
    """The topics some keyword of the title mentions."""
    return [topic for topic in topics if any(topic in keyword for keyword in title.keywords)]
