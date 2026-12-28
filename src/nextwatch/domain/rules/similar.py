"""Which titles are like a given one (FR-74). Pure.

Sharing "drama" says little, because a third of the catalogue does. So a genre or a word counts
for more the rarer it is, and the words of the synopsis say what the story is about.
"""

import math
import re
from collections import Counter
from collections.abc import Collection, Iterable, Sequence

from nextwatch.domain.entities.title import Role, Title
from nextwatch.domain.value_objects.ids import TitleId
from nextwatch.domain.value_objects.language import Language

# How much each kind of likeness is worth. The first two are shares between 0 and 1.
STORY = 14.0
GENRE = 6.0
MAKER = 3.0
ACTOR = 1.0
SAME_KIND = 1.0
SAME_TIME = 1.0
ACTORS_COUNTED = 3
# Words in more titles than this share describe films in general, not a story.
COMMON = 0.12
# Words that are in synopses because they are synopses.
BOILERPLATE = frozenset(
    [
        "film",
        "films",
        "movie",
        "series",
        "television",
        "american",
        "british",
        "produced",
        "directed",
        "written",
        "starring",
        "stars",
        "based",
        "released",
        "premiered",
        "season",
        "seasons",
        "episodes",
        "created",
        "drama",
        "comedy",
        "also",
        "first",
        "follows",
        "story",
        "role",
        "roles",
        "cast",
        "from",
        "with",
        "that",
        "this",
        "their",
        "they",
        "which",
        "after",
        "into",
        "about",
        "its",
        "his",
        "her",
        "the",
        "and",
        "was",
        "are",
        "has",
        "have",
        "been",
    ]
)


KEYWORD_WEIGHT = 3


class Similarity:
    """Built once for a catalogue; comparing two titles is then cheap."""

    def __init__(self, catalogue: Sequence[Title]) -> None:
        self._catalogue = tuple(catalogue)
        words = {t.id: Counter(_words(t)) for t in self._catalogue}
        size = max(len(self._catalogue), 1)
        in_titles = Counter(word for counts in words.values() for word in counts)
        rare = {
            word: math.log(size / n)
            for word, n in in_titles.items()
            # A word only one title has can match nothing.
            if 1 < n <= max(size * COMMON, 2)
        }
        genres = Counter(g for t in self._catalogue for g in t.genres)
        self._genre_weight = {g: math.log(1 + size / n) for g, n in genres.items()}
        self._story = {i: _unit(counts, rare) for i, counts in words.items()}

    def score(self, a: Title, b: Title) -> float:
        story_a, story_b = self._story.get(a.id, {}), self._story.get(b.id, {})
        story = sum(weight * story_b.get(word, 0.0) for word, weight in story_a.items())
        union = self._weigh(a.genres | b.genres)
        genre = self._weigh(a.genres & b.genres) / union if union else 0.0
        shared = a.person_ids & b.person_ids
        makers = {c.person_id for c in a.credits if c.role is not Role.ACTOR} & shared
        points = STORY * story + GENRE * genre
        points += MAKER * len(makers) + ACTOR * min(len(shared - makers), ACTORS_COUNTED)
        points += SAME_KIND if a.kind is b.kind else 0.0
        return points + SAME_TIME * (1 - min(abs(a.year - b.year), 30) / 30)

    def closest(self, title: Title, count: int, excluded: Collection[TitleId] = ()) -> list[Title]:
        candidates = [
            t
            for t in self._catalogue
            if t.id != title.id
            and t.id not in excluded
            and (t.genres & title.genres or t.person_ids & title.person_ids)
        ]
        candidates.sort(key=lambda t: (-self.score(title, t), -t.popularity, t.name))
        return candidates[:count]

    def _weigh(self, genres: Iterable[str]) -> float:
        return sum(self._genre_weight.get(g, 0.0) for g in genres)


def _words(title: Title) -> list[str]:
    synopsis = title.synopsis_in(Language.EN)
    text = f"{title.description} {synopsis.text if synopsis else ''}"
    # A title's own name is in its synopsis and says nothing about what else is like it.
    own = set(re.findall(r"[a-z]+", title.name.casefold()))
    words = [
        word
        for word in re.findall(r"[a-z]{3,}", text.casefold())
        if word not in BOILERPLATE and word not in own
    ]
    # People chose the keywords to say what a title is about, so each counts several times.
    return words + [f"keyword:{k}" for k in title.keywords] * KEYWORD_WEIGHT


def _unit(counts: Counter[str], rare: dict[str, float]) -> dict[str, float]:
    """A vector of length 1, so that a long synopsis does not win by being long."""
    weights = {w: (1 + math.log(n)) * rare[w] for w, n in counts.items() if w in rare}
    length = math.sqrt(sum(v * v for v in weights.values()))
    return {w: v / length for w, v in weights.items()} if length else {}
