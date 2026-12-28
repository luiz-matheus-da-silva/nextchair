"""FR-70: images are asked for once, and survive seeding again."""

from dataclasses import replace

from sqlalchemy import Engine

from catalogue import ALL, ORBIT
from nextwatch.data.fanart import best
from nextwatch.data.unit_of_work import SqlUnitOfWork
from nextwatch.domain.entities.title import Title
from nextwatch.services.ports.artwork import Art
from nextwatch.services.use_cases.artwork import fetch_artwork

POSTER = "https://assets.fanart.tv/fanart/orbit.jpg"


class FakeSource:
    def __init__(self, art: Art) -> None:
        self.asked: list[str] = []
        self._art = art

    def art(self, title: Title) -> Art:
        self.asked.append(title.id)
        return self._art


def seed(engine: Engine) -> None:
    with SqlUnitOfWork(engine) as uow:
        uow.catalog.save([replace(t, tmdb_id=42) if t == ORBIT else t for t in ALL])
        uow.commit()


def stored(engine: Engine) -> Title:
    with SqlUnitOfWork(engine) as uow:
        return next(t for t in uow.catalog.load() if t.id == ORBIT.id)


def test_images_are_asked_once_and_kept(engine: Engine) -> None:
    seed(engine)
    source = FakeSource(Art(POSTER, None))

    assert fetch_artwork(source, lambda: SqlUnitOfWork(engine)) == 1
    seed(engine)
    assert fetch_artwork(source, lambda: SqlUnitOfWork(engine)) == 0
    assert source.asked == [ORBIT.id]
    assert stored(engine).poster == POSTER


def test_a_title_without_images_is_not_asked_again(engine: Engine) -> None:
    seed(engine)
    source = FakeSource(Art())

    fetch_artwork(source, lambda: SqlUnitOfWork(engine))
    fetch_artwork(source, lambda: SqlUnitOfWork(engine))

    assert source.asked == [ORBIT.id]


def test_english_art_beats_more_liked_art_in_another_language() -> None:
    images = [
        {"url": "https://a/de.jpg", "lang": "de", "likes": "9"},
        {"url": "https://a/en.jpg", "lang": "en", "likes": "1"},
    ]

    assert best(images) == "https://a/en.jpg"
    assert best([{"url": "javascript:x"}]) is None
