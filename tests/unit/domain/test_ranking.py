"""Candidate selection (FR-20, FR-21, FR-24)."""

from catalogue import ALL, CHASE, LAUGH, NIGHT, SCREAM, SMILE
from nextwatch.domain.entities.taste import Taste
from nextwatch.domain.entities.title import Kind
from nextwatch.domain.rules.ranking import rank
from nextwatch.domain.value_objects.wishes import Wishes

THRILLER = Wishes(genres=frozenset({"thriller"}))


def test_wanted_and_unwanted_genres() -> None:
    wishes = Wishes(genres=frozenset({"thriller"}), not_genres=frozenset({"horror"}))

    assert rank(ALL, wishes, Taste()).titles == (CHASE, NIGHT)


def test_never_an_excluded_title() -> None:
    assert rank(ALL, THRILLER, Taste(), {CHASE.id, SCREAM.id}).titles == (NIGHT,)


def test_an_avoided_genre_is_left_out_unless_asked_for_now() -> None:
    avoids = Taste(avoided_genres=frozenset({"horror"}))

    assert SCREAM not in rank(ALL, THRILLER, avoids).titles
    assert rank(ALL, Wishes(genres=frozenset({"horror"})), avoids).titles == (SCREAM,)


def test_taste_reorders() -> None:
    likes = Taste(liked_genres=frozenset({"romance"}))

    ranked = rank(ALL, Wishes(genres=frozenset({"comedy"})), likes)

    assert ranked.titles == (SMILE, LAUGH)


def test_relaxes_the_period_and_says_so() -> None:
    wishes = Wishes(kind=Kind.SERIES, genres=frozenset({"thriller"}), year_to=1980)

    ranked = rank(ALL, wishes, Taste())

    assert (ranked.titles, ranked.relaxed) == ((NIGHT,), "the period")


def test_nothing_left() -> None:
    assert rank(ALL, THRILLER, Taste(), {t.id for t in ALL}).titles == ()
