"""FR-70: images are asked for once, and survive seeding again."""

from dataclasses import replace
from datetime import timedelta

from sqlalchemy import Engine

from catalogue import ALL, ORBIT
from nextwatch.data.tmdb import members, score, synopses
from nextwatch.data.unit_of_work import SqlUnitOfWork
from nextwatch.domain.entities.title import Role, Title
from nextwatch.services.ports.artwork import Art, Member
from nextwatch.services.use_cases.artwork import fetch_artwork

POSTER = "https://image.tmdb.org/t/p/w500/orbit.jpg"
WEEK = timedelta(days=7)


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

    assert fetch_artwork(source, lambda: SqlUnitOfWork(engine), WEEK) == 1
    seed(engine)
    assert fetch_artwork(source, lambda: SqlUnitOfWork(engine), WEEK) == 0
    assert source.asked == [ORBIT.id]
    assert stored(engine).poster == POSTER


def test_a_title_without_images_is_not_asked_again(engine: Engine) -> None:
    seed(engine)
    source = FakeSource(Art())

    fetch_artwork(source, lambda: SqlUnitOfWork(engine), WEEK)
    fetch_artwork(source, lambda: SqlUnitOfWork(engine), WEEK)

    assert source.asked == [ORBIT.id]


def test_a_synopsis_is_taken_from_the_preferred_region() -> None:
    def pt(region: str, text: str) -> dict[str, object]:
        return {"iso_639_1": "pt", "iso_3166_1": region, "data": {"overview": text}}

    data = {
        "overview": "In space.",
        "translations": {"translations": [pt("PT", "a"), pt("BR", "b")]},
    }

    assert [(s.language.value, s.text) for s in synopses(data, "https://x")] == [
        ("en", "In space."),
        ("pt", "b"),
    ]


def test_credits_are_directors_then_cast_in_billing_order() -> None:
    data = {
        "cast": [{"id": 1, "name": "Ana", "profile_path": "/a.jpg"}, {"id": 2, "name": "Bo"}],
        "crew": [
            {"id": 3, "name": "Cy", "job": "Director"},
            {"id": 4, "name": "Di", "job": "Editor"},
        ],
    }

    assert [m.name for m in members(data, [])] == ["Cy", "Ana", "Bo"]
    assert score({"vote_average": 0, "vote_count": 0}) == (None, 0)


def test_the_sources_cast_and_score_are_read_back(engine: Engine) -> None:
    seed(engine)
    lead = Member(9, "New Person", Role.ACTOR, "https://image.tmdb.org/t/p/w185/n.jpg")
    source = FakeSource(Art(POSTER, credits=(lead,), score=8.7, votes=20))

    fetch_artwork(source, lambda: SqlUnitOfWork(engine), WEEK)
    seed(engine)

    found = stored(engine)
    assert [(c.person_id, c.name) for c in found.credits] == [("tmdb:9", "New Person")]
    assert (found.score, found.votes) == (8.7, 20)


def test_the_whole_answer_is_kept_and_public_reviews_are_read_safely(engine: Engine) -> None:
    seed(engine)
    review = {
        "author": "Ana",
        "content": "Great\u200b film",
        "author_details": {"rating": 9},
        "created_at": "2024-05-02T10:00:00Z",
        "url": "javascript:alert(1)",
    }
    source = FakeSource(Art(POSTER, details={"budget": 5, "reviews": {"results": [review]}}))

    fetch_artwork(source, lambda: SqlUnitOfWork(engine), WEEK)

    with SqlUnitOfWork(engine) as uow:
        [found] = uow.catalog.public_reviews(ORBIT.id, 6)
    assert (found.text, found.score, found.written, found.url) == (
        "Great film",
        9,
        "2024-05-02",
        "",
    )


def test_an_old_answer_is_renewed_but_never_replaced_by_nothing(engine: Engine) -> None:
    seed(engine)
    fetch_artwork(
        FakeSource(Art(POSTER, score=7.0, details={})), lambda: SqlUnitOfWork(engine), WEEK
    )
    renewed = FakeSource(Art(POSTER, score=8.0, details={}))
    gone = FakeSource(Art())

    fetch_artwork(renewed, lambda: SqlUnitOfWork(engine), timedelta(0))
    fetch_artwork(gone, lambda: SqlUnitOfWork(engine), timedelta(0))

    assert renewed.asked == gone.asked == [ORBIT.id]
    assert (stored(engine).poster, stored(engine).score) == (POSTER, 8.0)
