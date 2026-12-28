"""One user's taste, ratings and watchlist. Every statement is scoped by the user (rule 5)."""

from collections.abc import Mapping
from datetime import datetime
from typing import Any

from sqlalchemy import Connection, delete, func, select, tuple_, update
from sqlalchemy.dialects.postgresql import insert

from nextwatch.data.tables import (
    app_user,
    rating,
    taste,
    taste_genre,
    taste_person,
    watchlist,
)
from nextwatch.domain.entities.review import Review, verdict_for
from nextwatch.domain.entities.taste import Taste
from nextwatch.domain.entities.title import Kind
from nextwatch.domain.value_objects.ids import PersonId, TitleId, UserId
from nextwatch.domain.value_objects.language import Language
from nextwatch.domain.value_objects.verdict import Verdict


class SqlMemoryRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def add_user(self, user_id: UserId, name: str, now: datetime) -> None:
        statement = insert(app_user).values(id=user_id, name=name, created_at=now)
        self._connection.execute(statement.on_conflict_do_nothing())

    def user_name(self, user_id: UserId) -> str | None:
        query = select(app_user.c.name).where(app_user.c.id == user_id)
        return self._connection.execute(query).scalar_one_or_none()

    def language(self, user_id: UserId) -> Language:
        query = select(app_user.c.language).where(app_user.c.id == user_id)
        return Language(self._connection.execute(query).scalar_one_or_none() or "en")

    def set_language(self, user_id: UserId, language: Language) -> None:
        self._connection.execute(
            update(app_user).where(app_user.c.id == user_id).values(language=language.value)
        )

    def taste(self, user_id: UserId) -> Taste:
        row = self._connection.execute(
            select(taste).where(taste.c.user_id == user_id)
        ).one_or_none()
        genres = self._connection.execute(
            select(taste_genre).where(taste_genre.c.user_id == user_id)
        ).all()
        people = self._connection.execute(
            select(taste_person.c.person_id).where(taste_person.c.user_id == user_id)
        ).scalars()
        return Taste(
            kind_preference=Kind(row.kind_preference) if row and row.kind_preference else None,
            liked_genres=frozenset(g.genre for g in genres if g.liked),
            avoided_genres=frozenset(g.genre for g in genres if not g.liked),
            liked_people=frozenset(PersonId(p) for p in people),
            note=row.note if row else None,
        )

    def save_taste(self, user_id: UserId, new: Taste, now: datetime) -> None:
        values = {
            "kind_preference": new.kind_preference.value if new.kind_preference else None,
            "note": new.note,
            "updated_at": now,
        }
        self._connection.execute(
            insert(taste)
            .values(user_id=user_id, **values)
            .on_conflict_do_update(index_elements=[taste.c.user_id], set_=values)
        )
        self._connection.execute(delete(taste_genre).where(taste_genre.c.user_id == user_id))
        self._connection.execute(delete(taste_person).where(taste_person.c.user_id == user_id))
        genres = [{"user_id": user_id, "genre": g, "liked": 1} for g in new.liked_genres]
        genres += [{"user_id": user_id, "genre": g, "liked": 0} for g in new.avoided_genres]
        if genres:
            self._connection.execute(insert(taste_genre), genres)
        if new.liked_people:
            self._connection.execute(
                insert(taste_person),
                [{"user_id": user_id, "person_id": p} for p in new.liked_people],
            )

    def ratings(self, user_id: UserId) -> Mapping[TitleId, Verdict]:
        query = select(rating).where(rating.c.user_id == user_id)
        return {TitleId(r.title_id): Verdict(r.verdict) for r in self._connection.execute(query)}

    def rate(self, user_id: UserId, title_id: TitleId, verdict: Verdict, now: datetime) -> None:
        values = {"verdict": verdict.value, "updated_at": now}
        self._connection.execute(
            insert(rating)
            .values(user_id=user_id, title_id=title_id, **values)
            .on_conflict_do_update(
                index_elements=[rating.c.user_id, rating.c.title_id], set_=values
            )
        )

    def reviews(self, user_id: UserId) -> Mapping[TitleId, Review]:
        query = select(rating).where(rating.c.user_id == user_id, rating.c.stars.is_not(None))
        return {TitleId(r.title_id): _review(r) for r in self._connection.execute(query)}

    def review_page(
        self, user_id: UserId, after: str | None, limit: int
    ) -> tuple[tuple[Review, ...], str | None, int]:
        mine = (rating.c.user_id == user_id, rating.c.stars.is_not(None))
        total = self._connection.execute(select(func.count()).where(*mine)).scalar_one()
        query = select(rating).where(*mine)
        if key := _cursor(after):
            # Continues from the last row seen, so that a new review never repeats one.
            query = query.where(tuple_(rating.c.updated_at, rating.c.title_id) < key)
        query = query.order_by(rating.c.updated_at.desc(), rating.c.title_id.desc())
        rows = self._connection.execute(query.limit(limit + 1)).all()
        more = len(rows) > limit
        rows = rows[:limit]
        following = f"{rows[-1].updated_at.isoformat()}|{rows[-1].title_id}" if more else None
        return tuple(_review(r) for r in rows), following, total

    def save_review(self, user_id: UserId, review: Review, now: datetime) -> None:
        values = {
            "verdict": verdict_for(review.stars).value,
            "stars": review.stars,
            "review": review.text or None,
            "praised": list(review.praised),
            "criticised": list(review.criticised),
            "updated_at": now,
        }
        self._connection.execute(
            insert(rating)
            .values(user_id=user_id, title_id=review.title_id, **values)
            .on_conflict_do_update(
                index_elements=[rating.c.user_id, rating.c.title_id], set_=values
            )
        )

    def forget_title(self, user_id: UserId, title_id: TitleId) -> None:
        self._connection.execute(
            delete(rating).where(rating.c.user_id == user_id, rating.c.title_id == title_id)
        )

    def watchlist(self, user_id: UserId) -> tuple[TitleId, ...]:
        query = (
            select(watchlist.c.title_id)
            .where(watchlist.c.user_id == user_id)
            .order_by(watchlist.c.added_at, watchlist.c.title_id)
        )
        return tuple(TitleId(t) for t in self._connection.execute(query).scalars())

    def watch(self, user_id: UserId, title_id: TitleId, now: datetime) -> None:
        statement = insert(watchlist).values(user_id=user_id, title_id=title_id, added_at=now)
        self._connection.execute(statement.on_conflict_do_nothing())

    def unwatch(self, user_id: UserId, title_id: TitleId) -> None:
        self._connection.execute(
            delete(watchlist).where(
                watchlist.c.user_id == user_id, watchlist.c.title_id == title_id
            )
        )

    def erase(self, user_id: UserId) -> None:
        for table in (rating, watchlist, taste, taste_genre, taste_person):
            self._connection.execute(delete(table).where(table.c.user_id == user_id))


def _review(row: Any) -> Review:
    return Review(
        written_at=row.updated_at,
        title_id=TitleId(row.title_id),
        stars=row.stars,
        text=row.review or "",
        praised=tuple(row.praised),
        criticised=tuple(row.criticised),
    )


def _cursor(after: str | None) -> tuple[datetime, str] | None:
    """An unreadable cursor starts from the beginning."""
    moment, separator, title_id = (after or "").partition("|")
    try:
        return (datetime.fromisoformat(moment), title_id) if separator else None
    except ValueError:
        return None
