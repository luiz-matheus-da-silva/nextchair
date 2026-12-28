"""Content-based scoring for "Recommended for you" (design.md, section 4.1). Pure."""

import math
from collections import Counter, defaultdict
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from random import Random
from typing import Literal

from nextwatch.domain.entities.review import points
from nextwatch.domain.entities.taste import Taste
from nextwatch.domain.entities.title import Role, Title
from nextwatch.domain.rules.ranking import POPULARITY_SCALE
from nextwatch.domain.value_objects.ids import PersonId, TitleId
from nextwatch.domain.value_objects.verdict import Verdict

MAX_FOR_YOU = 24
# Starting values, to be tuned once there are real reviews.
STATED_TASTE = 2
DIRECTOR_WEIGHT = 1.5
ACTOR_WEIGHT = 0.5
DECADE_WEIGHT = 0.5
# How many liked titles take turns being named for one feature. Few enough that each still gathers
# the titles a row of its own needs.
NAMED_PER_FEATURE = 3


@dataclass(frozen=True, slots=True)
class Opinion:
    verdict: Verdict
    stars: int | None = None

    @property
    def points(self) -> int:
        return points(self.verdict, self.stars)


@dataclass(frozen=True, slots=True)
class Reason:
    """Why a title is suggested. Channels put it into words, in the user's language."""

    kind: Literal["rated", "genre", "people"]
    title: Title | None = None
    stars: int | None = None
    genre: str = ""


@dataclass(frozen=True, slots=True)
class Suggestion:
    title: Title
    # None for a popular title offered when nothing is known.
    reason: Reason | None = None


@dataclass(frozen=True, slots=True)
class ForYou:
    personal: bool
    suggestions: tuple[Suggestion, ...]


@dataclass(frozen=True, slots=True)
class _Part:
    value: float
    # ("genre", "drama"), ("person", "Q1") or ("decade", 1990), to find what explains it.
    feature: tuple[str, object]


class _Profile:
    """The user's taste vector: points for every genre, person and decade."""

    def __init__(
        self, rated: list[tuple[Title, Opinion]], taste: Taste, catalogue: Collection[Title]
    ) -> None:
        self.genres: defaultdict[str, float] = defaultdict(float)
        self.people: defaultdict[PersonId, float] = defaultdict(float)
        self.decades: defaultdict[int, float] = defaultdict(float)
        for title, opinion in rated:
            for genre in title.genres:
                self.genres[genre] += opinion.points
            for person_id in title.person_ids:
                self.people[person_id] += opinion.points
            self.decades[_decade(title)] += opinion.points
        for genre in taste.liked_genres:
            self.genres[genre] += STATED_TASTE
        for person_id in taste.liked_people:
            self.people[person_id] += STATED_TASTE
        # Inverse document frequency: a genre that most titles have says little.
        counts = Counter(genre for title in catalogue for genre in title.genres)
        self.rarity = {g: math.log2(len(catalogue) / n) for g, n in counts.items()}

    def parts(self, title: Title) -> list[_Part]:
        # Divided by the square root of the count: more matching genres score higher, while a
        # title cannot win just by being filed under many. Plain averaging favoured one genre.
        spread = math.sqrt(len(title.genres))
        parts = [
            _Part(self.genres.get(g, 0) * self.rarity[g] / spread, ("genre", g))
            for g in title.genres
        ]
        for person_id, role in {(c.person_id, c.role) for c in title.credits}:
            weight = DIRECTOR_WEIGHT if role is Role.DIRECTOR else ACTOR_WEIGHT
            parts.append(_Part(weight * self.people.get(person_id, 0), ("person", person_id)))
        decade = _decade(title)
        parts.append(_Part(DECADE_WEIGHT * self.decades.get(decade, 0), ("decade", decade)))
        return parts


def for_you(
    catalogue: Collection[Title],
    taste: Taste,
    opinions: Mapping[TitleId, Opinion],
    chance: Random | None = None,
) -> ForYou:
    """`chance` varies which liked title a reason names; without it the order is fixed."""
    by_id = {t.id: t for t in catalogue}
    rated = [(by_id[i], o) for i, o in opinions.items() if i in by_id]
    profile = _Profile(rated, taste, catalogue)
    candidates = [
        t
        for t in catalogue
        if t.id not in opinions
        and not t.genres & taste.avoided_genres
        and (taste.kind_preference is None or t.kind is taste.kind_preference)
    ]

    scored: list[tuple[float, str, Title, _Part]] = []
    for title in candidates:
        parts = profile.parts(title)
        best = max(parts, key=lambda p: (p.value, str(p.feature)))
        total = sum(p.value for p in parts)
        # Something has to speak for a title, and not be outweighed by what speaks against.
        if best.value > 0 and total > 0:
            scored.append((total + _popularity(title), title.name, title, best))
    if scored:
        scored.sort(key=lambda s: (-s[0], s[1]))
        names = _Names(rated, taste, chance)
        return ForYou(
            True,
            tuple(
                Suggestion(title, names.reason(part)) for _, _, title, part in scored[:MAX_FOR_YOU]
            ),
        )
    popular = sorted(candidates, key=lambda t: (-t.popularity, t.name))[:MAX_FOR_YOU]
    return ForYou(False, tuple(Suggestion(t) for t in popular))


def affinity(
    catalogue: Collection[Title], opinions: Mapping[TitleId, Opinion]
) -> dict[TitleId, float]:
    """How much each title resembles what was rated, for ordering candidates in the chat."""
    by_id = {t.id: t for t in catalogue}
    rated = [(by_id[i], o) for i, o in opinions.items() if i in by_id]
    if not rated:
        return {}
    # The stated taste is left out: the ranking already counts it.
    profile = _Profile(rated, Taste(), catalogue)
    return {t.id: sum(p.value for p in profile.parts(t)) for t in catalogue}


class _Names:
    """Puts a liked title to each reason, spreading the names over the list (FR-62)."""

    def __init__(
        self, rated: list[tuple[Title, Opinion]], taste: Taste, chance: Random | None
    ) -> None:
        liked = [(t, o) for t, o in rated if o.points > 0]
        liked.sort(key=lambda s: (-s[1].points, -s[0].popularity, s[0].name))
        if chance:
            chance.shuffle(liked)
        self._liked = liked
        self._taste = taste
        self._turns: dict[tuple[str, object], list[tuple[Title, Opinion]]] = {}
        self._asked: Counter[tuple[str, object]] = Counter()
        self._taken: set[TitleId] = set()

    def reason(self, part: _Part) -> Reason:
        """Names the opinion or statement behind the largest part of the score."""
        kind, value = part.feature
        turns = self._turns.get(part.feature)
        if turns is None:
            turns = self._turns[part.feature] = self._sharing(part.feature)
        if turns:
            title, opinion = turns[self._asked[part.feature] % len(turns)]
            self._asked[part.feature] += 1
            return Reason("rated", title=title, stars=opinion.stars)
        if kind == "genre" and value in self._taste.liked_genres:
            return Reason("genre", genre=str(value))
        return Reason("people")

    def _sharing(self, feature: tuple[str, object]) -> list[tuple[Title, Opinion]]:
        kind, value = feature
        sharing = [
            (title, opinion)
            for title, opinion in self._liked
            if (kind == "genre" and value in title.genres)
            or (kind == "person" and value in title.person_ids)
            or (kind == "decade" and value == _decade(title))
        ]
        # A title no other reason has named yet goes first; the sort is otherwise stable.
        sharing.sort(key=lambda s: s[0].id in self._taken)
        chosen = sharing[:NAMED_PER_FEATURE]
        self._taken.update(title.id for title, _ in chosen)
        return chosen


def _decade(title: Title) -> int:
    return title.year // 10 * 10


def _popularity(title: Title) -> float:
    return min(title.popularity / POPULARITY_SCALE, 1.0)
