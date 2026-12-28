from collections.abc import Mapping
from datetime import datetime
from typing import Protocol

from nextwatch.domain.entities.review import Review
from nextwatch.domain.entities.taste import Taste
from nextwatch.domain.value_objects.ids import TitleId, UserId
from nextwatch.domain.value_objects.verdict import Verdict


class MemoryRepository(Protocol):
    """Everything stored about one user. Every method takes the user (rule 5)."""

    def add_user(self, user_id: UserId, name: str, now: datetime) -> None: ...

    def user_name(self, user_id: UserId) -> str | None: ...

    def taste(self, user_id: UserId) -> Taste: ...

    def save_taste(self, user_id: UserId, taste: Taste, now: datetime) -> None: ...

    def ratings(self, user_id: UserId) -> Mapping[TitleId, Verdict]: ...

    def rate(self, user_id: UserId, title_id: TitleId, verdict: Verdict, now: datetime) -> None: ...

    def reviews(self, user_id: UserId) -> Mapping[TitleId, Review]:
        """The titles given stars."""
        ...

    def save_review(self, user_id: UserId, review: Review, now: datetime) -> None: ...

    def forget_title(self, user_id: UserId, title_id: TitleId) -> None:
        """Remove the review and the feedback for one title."""
        ...

    def watchlist(self, user_id: UserId) -> tuple[TitleId, ...]: ...

    def watch(self, user_id: UserId, title_id: TitleId, now: datetime) -> None: ...

    def unwatch(self, user_id: UserId, title_id: TitleId) -> None: ...

    def erase(self, user_id: UserId) -> None:
        """Remove taste, ratings and watchlist. The account stays."""
        ...
