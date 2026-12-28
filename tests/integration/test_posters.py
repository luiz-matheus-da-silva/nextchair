"""FR-70: posters are fetched once, and survive seeding again."""

from dataclasses import replace

from sqlalchemy import Engine

from catalogue import ALL, ORBIT
from nextwatch.data.unit_of_work import SqlUnitOfWork
from nextwatch.domain.entities.title import Kind
from nextwatch.services.use_cases.posters import fetch_posters


class FakeSource:
    def __init__(self) -> None:
        self.asked: list[int] = []

    def poster_path(self, kind: Kind, tmdb_id: int) -> str | None:
        self.asked.append(tmdb_id)
        return "/orbit.jpg"


def test_posters_are_asked_once_and_kept(engine: Engine) -> None:
    catalogue = [replace(t, tmdb_id=42) if t == ORBIT else t for t in ALL]

    def seed() -> None:
        with SqlUnitOfWork(engine) as uow:
            uow.catalog.save(catalogue)
            uow.commit()

    seed()
    source = FakeSource()

    assert fetch_posters(source, lambda: SqlUnitOfWork(engine)) == 1
    seed()
    assert fetch_posters(source, lambda: SqlUnitOfWork(engine)) == 0
    assert source.asked == [42]
    with SqlUnitOfWork(engine) as uow:
        assert next(t for t in uow.catalog.load() if t.id == ORBIT.id).poster == "/orbit.jpg"
