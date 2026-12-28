"""FR-61 to FR-63, AC-08."""

from collections import Counter
from dataclasses import replace
from random import Random

from catalogue import ALL, CHASE, NIGHT, ORBIT, ORBIT_AGAIN, SCREAM, title
from nextwatch.domain.entities.review import points
from nextwatch.domain.entities.taste import Taste
from nextwatch.domain.rules.for_you import Opinion, Reason, for_you
from nextwatch.domain.value_objects.ids import TitleId
from nextwatch.domain.value_objects.verdict import Verdict


def test_stars_become_points() -> None:
    assert [points(Verdict.SEEN, stars) for stars in (1, 3, 5)] == [-2, 0, 2]
    assert points(Verdict.LIKED, None) == 1
    # A later "not for me" outranks the five stars given before.
    assert points(Verdict.DISLIKED, 5) == -1


def test_a_good_review_raises_titles_like_it_and_says_why() -> None:
    result = for_you(ALL, Taste(), {ORBIT.id: Opinion(Verdict.LIKED, 5)})

    assert result.personal
    assert result.suggestions[0].title == ORBIT_AGAIN
    assert result.suggestions[0].reason == Reason("rated", title=ORBIT, stars=5)
    assert ORBIT not in [s.title for s in result.suggestions]


def test_a_bad_review_keeps_titles_like_it_away() -> None:
    result = for_you(
        ALL,
        Taste(),
        {SCREAM.id: Opinion(Verdict.DISLIKED, 1), ORBIT.id: Opinion(Verdict.LIKED, 5)},
    )

    titles = [s.title for s in result.suggestions]
    assert CHASE not in titles and NIGHT not in titles


def test_stated_taste_is_used_before_any_review() -> None:
    result = for_you(ALL, Taste(liked_genres=frozenset({"thriller"})), {})

    assert result.personal
    assert result.suggestions[0].reason == Reason("genre", genre="thriller")


def test_knowing_nothing_offers_popular_titles_without_reasons() -> None:
    result = for_you(ALL, Taste(), {})

    assert not result.personal
    assert result.suggestions[0].title == ORBIT
    assert {s.reason for s in result.suggestions} == {None}


def test_matching_two_genres_beats_matching_one() -> None:
    catalogue = [
        title(1, "Liked", "comedy", "war"),
        title(2, "Both", "comedy", "war", year=1950, popularity=1),
        title(3, "One", "war", year=1960, popularity=1),
        *(title(n, f"Filler {n}", "drama", year=1900, popularity=1) for n in range(10, 20)),
        title(4, "Other comedy", "comedy", year=1970, popularity=1),
    ]

    result = for_you(catalogue, Taste(), {catalogue[0].id: Opinion(Verdict.LIKED, 5)})

    assert result.suggestions[0].title.name == "Both"


def test_a_rare_genre_counts_more_than_a_common_one() -> None:
    catalogue = [
        title(1, "Liked", "drama", "western"),
        title(2, "Drama", "drama", year=1950, popularity=100),
        title(3, "Western", "western", year=1960, popularity=10),
        *(title(n, f"Filler {n}", "drama", year=1900, popularity=1) for n in range(10, 20)),
    ]

    result = for_you(catalogue, Taste(), {catalogue[0].id: Opinion(Verdict.LIKED, 5)})

    assert result.suggestions[0].title.name == "Western"


def test_reasons_take_turns_between_the_liked_titles_that_explain_them() -> None:
    first, second = ORBIT, replace(ORBIT, id=TitleId("second"), name="Second")
    others = [replace(ORBIT, id=TitleId(f"o{n}"), name=f"Other {n}") for n in range(6)]
    liked = {first.id: Opinion(Verdict.LIKED, 5), second.id: Opinion(Verdict.LIKED, 5)}

    result = for_you([first, second, *others], Taste(), liked, Random(1))

    named = [s.reason.title.id for s in result.suggestions if s.reason and s.reason.title]
    assert Counter(named) == {first.id: 3, second.id: 3}
