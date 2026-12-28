from dataclasses import replace
from random import Random

from catalogue import ORBIT
from nextwatch.domain.entities.title import Title
from nextwatch.domain.rules.because import because_rows
from nextwatch.domain.rules.similar import Similarity
from nextwatch.domain.value_objects.ids import TitleId


def copy(name: str, genre: str) -> Title:
    return replace(ORBIT, id=TitleId(name), name=name, genres=frozenset({genre}), credits=())


def test_each_liked_title_gets_a_row_of_what_resembles_it_and_is_not_rated() -> None:
    liked = [copy("a", "drama"), copy("b", "horror")]
    others = [copy(f"d{n}", "drama") for n in range(5)] + [
        copy(f"h{n}", "horror") for n in range(5)
    ]
    disliked = copy("c", "drama")
    rated = {liked[0]: 5, liked[1]: 4, disliked: 2}
    mine = {t.id for t in rated}

    rows = because_rows(rated, Similarity([*liked, disliked, *others]), mine, Random(3))

    assert sorted((r.title.name, r.stars) for r in rows) == [("a", 5), ("b", 4)]
    for row in rows:
        assert {t.genres for t in row.similar} == {row.title.genres}
        assert not {t.id for t in row.similar} & mine
