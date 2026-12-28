from collections import defaultdict
from collections.abc import Mapping, Sequence

from sqlalchemy import Connection, delete, select, update
from sqlalchemy.dialects.postgresql import insert

from nextwatch.data.tables import person, title, title_genre, title_person
from nextwatch.domain.entities.title import Credit, Kind, Role, Synopsis, Title
from nextwatch.domain.value_objects.ids import PersonId, TitleId
from nextwatch.domain.value_objects.language import Language
from nextwatch.services.ports.artwork import Art


class SqlCatalogRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def load(self) -> Sequence[Title]:
        genres: defaultdict[str, set[str]] = defaultdict(set)
        for row in self._connection.execute(select(title_genre)):
            genres[row.title_id].add(row.genre)
        credits: defaultdict[str, list[Credit]] = defaultdict(list)
        joined = (
            select(title_person.c.title_id, title_person.c.role, person.c.id, person.c.name)
            .join(person, person.c.id == title_person.c.person_id)
            .order_by(title_person.c.position)
        )
        for credit in self._connection.execute(joined):
            credits[credit.title_id].append(
                Credit(PersonId(credit.id), credit.name, Role(credit.role))
            )
        return tuple(
            Title(
                id=TitleId(row.id),
                kind=Kind(row.kind),
                name=row.name,
                year=row.year,
                description=row.description,
                popularity=row.popularity,
                genres=frozenset(genres[row.id]),
                credits=tuple(credits[row.id]),
                tmdb_id=row.tmdb_id,
                poster=row.poster,
                backdrop=row.backdrop,
                tvdb_id=row.tvdb_id,
                name_es=row.name_es,
                name_pt=row.name_pt,
                description_es=row.description_es,
                description_pt=row.description_pt,
                synopses=tuple(
                    Synopsis(Language(code), value["text"], value["url"])
                    for code, value in row.synopses.items()
                ),
            )
            for row in self._connection.execute(select(title))
        )

    def save(self, titles: Sequence[Title]) -> None:
        if not titles:
            return
        statement = insert(title)
        self._connection.execute(
            statement.on_conflict_do_update(
                index_elements=[title.c.id],
                set_={
                    c: statement.excluded[c]
                    for c in (
                        "kind",
                        "name",
                        "year",
                        "description",
                        "popularity",
                        "tmdb_id",
                        "tvdb_id",
                        "name_es",
                        "name_pt",
                        "description_es",
                        "description_pt",
                        "synopses",
                    )
                },
            ),
            [
                {
                    "id": t.id,
                    "kind": t.kind.value,
                    "name": t.name,
                    "year": t.year,
                    "description": t.description,
                    "popularity": t.popularity,
                    "tmdb_id": t.tmdb_id,
                    "tvdb_id": t.tvdb_id,
                    "name_es": t.name_es,
                    "name_pt": t.name_pt,
                    "description_es": t.description_es,
                    "description_pt": t.description_pt,
                    "synopses": {
                        s.language.value: {"text": s.text, "url": s.url} for s in t.synopses
                    },
                }
                for t in titles
            ],
        )
        ids = [t.id for t in titles]
        self._connection.execute(delete(title_genre).where(title_genre.c.title_id.in_(ids)))
        self._connection.execute(delete(title_person).where(title_person.c.title_id.in_(ids)))
        if genres := [{"title_id": t.id, "genre": g} for t in titles for g in t.genres]:
            self._connection.execute(insert(title_genre), genres)
        people = {c.person_id: c.name for t in titles for c in t.credits}
        if people:
            self._connection.execute(
                insert(person).on_conflict_do_nothing(),
                [{"id": key, "name": name} for key, name in people.items()],
            )
        credits = {
            (t.id, c.person_id, c.role.value): position
            for t in titles
            for position, c in enumerate(t.credits)
        }
        if credits:
            self._connection.execute(
                insert(title_person),
                [
                    {"title_id": t, "person_id": p, "role": r, "position": n}
                    for (t, p, r), n in credits.items()
                ],
            )

    def save_art(self, art: Mapping[TitleId, Art]) -> None:
        for title_id, images in art.items():
            # "" records that the question was asked and there was nothing.
            self._connection.execute(
                update(title)
                .where(title.c.id == title_id)
                .values(poster=images.poster or "", backdrop=images.backdrop)
            )
