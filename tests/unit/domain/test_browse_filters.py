from dataclasses import replace

from catalogue import ALL
from nextwatch.domain.entities.offer import Offer, Way
from nextwatch.domain.rules.browse import Filters, Sort, browse

FIRST, SECOND, THIRD = ALL[0], ALL[1], ALL[2]


def found(filters: Filters, *titles: object) -> list[str]:
    return [t.id for t in browse([("", t) for t in titles], filters, None, 10).titles]  # type: ignore[misc]


def test_a_service_and_a_language_narrow_the_list() -> None:
    there = replace(FIRST, offers=(Offer("Netflix", Way.STREAM),), original_language="ja")
    rented = replace(SECOND, offers=(Offer("Netflix", Way.RENT),), original_language="ja")

    assert found(Filters(service="netflix", language="ja"), there, rented, THIRD) == [there.id]


def test_a_score_with_few_votes_neither_filters_nor_leads() -> None:
    trusted = replace(FIRST, score=7.5, votes=900)
    lucky = replace(SECOND, score=10.0, votes=2)

    assert found(Filters(min_score=7), lucky, trusted) == [trusted.id]
    assert found(Filters(sort=Sort.SCORE), lucky, trusted) == [trusted.id, lucky.id]
