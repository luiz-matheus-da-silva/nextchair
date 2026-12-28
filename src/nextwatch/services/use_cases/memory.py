"""Reads and writes what is stored about a user (FR-30, FR-31, FR-41 to FR-44)."""

from collections.abc import Mapping

from nextwatch.domain.entities.review import Review
from nextwatch.domain.entities.taste import Taste, TasteChange
from nextwatch.domain.rules.clean import visible
from nextwatch.domain.value_objects.ids import TitleId, UserId
from nextwatch.domain.value_objects.language import Language
from nextwatch.domain.value_objects.verdict import Verdict
from nextwatch.services.ports.clock import Clock
from nextwatch.services.ports.unit_of_work import UnitOfWorkFactory


class Memory:
    def __init__(self, unit_of_work: UnitOfWorkFactory, clock: Clock) -> None:
        self._unit_of_work = unit_of_work
        self._clock = clock

    def register(self, user_id: UserId, name: str | None = None) -> None:
        """Create the user on first use. A name given later replaces none."""
        with self._unit_of_work() as uow:
            uow.memory.add_user(user_id, visible(name or "").strip(), self._clock.now())
            uow.commit()

    def name(self, user_id: UserId) -> str | None:
        with self._unit_of_work() as uow:
            return uow.memory.user_name(user_id)

    def language(self, user_id: UserId) -> Language:
        with self._unit_of_work() as uow:
            return uow.memory.language(user_id)

    def set_language(self, user_id: UserId, language: Language) -> None:
        with self._unit_of_work() as uow:
            uow.memory.set_language(user_id, language)
            uow.commit()

    def taste(self, user_id: UserId) -> Taste:
        with self._unit_of_work() as uow:
            return uow.memory.taste(user_id)

    def change_taste(self, user_id: UserId, change: TasteChange) -> TasteChange | None:
        """Apply a change and return how to undo it, or None when nothing changed."""
        with self._unit_of_work() as uow:
            before = uow.memory.taste(user_id)
            after = before.apply(change)
            if after == before:
                return None
            uow.memory.save_taste(user_id, after, self._clock.now())
            uow.commit()
        return before.undo_of(change)

    def ratings(self, user_id: UserId) -> Mapping[TitleId, Verdict]:
        with self._unit_of_work() as uow:
            return uow.memory.ratings(user_id)

    def rate(self, user_id: UserId, title_id: TitleId, verdict: Verdict) -> None:
        with self._unit_of_work() as uow:
            uow.memory.rate(user_id, title_id, verdict, self._clock.now())
            # What has been watched does not need to be on the list to watch.
            uow.memory.unwatch(user_id, title_id)
            uow.commit()

    def reviews(self, user_id: UserId) -> Mapping[TitleId, Review]:
        with self._unit_of_work() as uow:
            return uow.memory.reviews(user_id)

    def review_page(
        self, user_id: UserId, after: str | None, limit: int
    ) -> tuple[tuple[Review, ...], str | None, int]:
        with self._unit_of_work() as uow:
            return uow.memory.review_page(user_id, after, limit)

    def save_review(self, user_id: UserId, review: Review) -> None:
        with self._unit_of_work() as uow:
            uow.memory.save_review(user_id, review, self._clock.now())
            uow.memory.unwatch(user_id, review.title_id)
            uow.commit()

    def forget_title(self, user_id: UserId, title_id: TitleId) -> None:
        with self._unit_of_work() as uow:
            uow.memory.forget_title(user_id, title_id)
            uow.commit()

    def watchlist(self, user_id: UserId) -> tuple[TitleId, ...]:
        with self._unit_of_work() as uow:
            return uow.memory.watchlist(user_id)

    def watch(self, user_id: UserId, title_id: TitleId) -> None:
        with self._unit_of_work() as uow:
            uow.memory.watch(user_id, title_id, self._clock.now())
            uow.commit()

    def unwatch(self, user_id: UserId, title_id: TitleId) -> None:
        with self._unit_of_work() as uow:
            uow.memory.unwatch(user_id, title_id)
            uow.commit()

    def erase(self, user_id: UserId) -> None:
        with self._unit_of_work() as uow:
            uow.memory.erase(user_id)
            uow.commit()
