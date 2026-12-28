"""Lasting taste (FR-41, FR-42, FR-44)."""

import pytest

from nextwatch.domain.entities.taste import Taste, TasteChange
from nextwatch.domain.entities.title import Kind

HORROR = frozenset({"horror"})


def test_the_latest_statement_wins() -> None:
    liked = Taste().apply(TasteChange(like_genres=HORROR))

    avoided = liked.apply(TasteChange(avoid_genres=HORROR))

    assert (avoided.liked_genres, avoided.avoided_genres) == (frozenset(), HORROR)


@pytest.mark.parametrize(
    "change",
    [
        TasteChange(like_genres=HORROR),
        TasteChange(avoid_genres=frozenset({"comedy"})),
        TasteChange(kind=Kind.SERIES),
        TasteChange(note="short ones"),
        TasteChange(forget_genres=frozenset({"comedy"})),
    ],
)
def test_every_change_can_be_undone(change: TasteChange) -> None:
    before = Taste(liked_genres=frozenset({"comedy"}))

    assert before.apply(change).apply(before.undo_of(change)) == before
