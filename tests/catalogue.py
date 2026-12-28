"""A small invented catalogue, so that results in tests are certain."""

from nextwatch.domain.entities.title import Credit, Kind, Role, Title
from nextwatch.domain.value_objects.ids import PersonId, TitleId

ANA = Credit(PersonId("Q900"), "Ana Lima", Role.DIRECTOR)


def title(
    number: int,
    name: str,
    *genres: str,
    kind: Kind = Kind.MOVIE,
    year: int = 2000,
    popularity: int = 50,
    credits: tuple[Credit, ...] = (),
) -> Title:
    return Title(
        id=TitleId(f"Q{number}"),
        kind=kind,
        name=name,
        year=year,
        description=f"a {genres[0]} title",
        popularity=popularity,
        genres=frozenset(genres),
        credits=credits,
    )


LAUGH = title(1, "Big Laugh", "comedy", popularity=100)
SMILE = title(2, "Small Smile", "comedy", "romance", year=1995, popularity=80)
CHASE = title(3, "The Chase", "thriller", "crime", popularity=90, credits=(ANA,))
NIGHT = title(4, "Night Case", "thriller", "mystery", kind=Kind.SERIES, popularity=70)
ORBIT = title(5, "Orbit", "science fiction", "drama", year=2015, popularity=120)
SCREAM = title(6, "Scream House", "horror", "thriller", popularity=60)
ORBIT_AGAIN = title(7, "Orbit Returns", "science fiction", year=2020, popularity=40)
ALL = (LAUGH, SMILE, CHASE, NIGHT, ORBIT, SCREAM, ORBIT_AGAIN)
