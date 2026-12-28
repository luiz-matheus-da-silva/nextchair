"""FR-74."""

from nextwatch.domain.entities.title import Kind, Title
from nextwatch.domain.rules.similar import Similarity
from nextwatch.domain.value_objects.ids import TitleId


def title(ident: str, about: str, *genres: str, popularity: int = 0) -> Title:
    return Title(
        id=TitleId(ident),
        kind=Kind.SERIES,
        name=ident,
        year=2020,
        description=about,
        popularity=popularity,
        genres=frozenset(genres),
    )


def test_the_story_counts_more_than_being_well_known() -> None:
    source = title("Q1", "players risk their lives in deadly survival games", "thriller")
    alike = title("Q2", "a deadly survival contest of games", "thriller")
    famous = title("Q3", "a mafia family in New York", "thriller", popularity=200)
    catalogue = [source, alike, famous, title("Q4", "a mafia boss", "drama")]

    assert Similarity(catalogue).closest(source, 2) == [alike, famous]


def test_a_rare_shared_genre_counts_more_than_a_common_one() -> None:
    source = title("Q1", "", "western", "drama")
    western = title("Q2", "", "western")
    drama = title("Q3", "", "drama")
    others = [title(f"Q{n}", "", "drama") for n in range(4, 12)]

    assert Similarity([source, western, drama, *others]).closest(source, 1) == [western]


def test_nothing_unrelated_is_offered() -> None:
    source = title("Q1", "", "western")

    assert Similarity([source, title("Q2", "", "comedy")]).closest(source, 5) == []
