from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol

from nextwatch.domain.entities.title import Role, Synopsis, Title


@dataclass(frozen=True, slots=True)
class Member:
    """Someone in a title's credits, as the source has them."""

    source_id: int
    name: str
    role: Role
    photo: str | None = None


@dataclass(frozen=True, slots=True)
class Art:
    """What the image source holds about a title; None or empty where it has nothing."""

    poster: str | None = None
    backdrop: str | None = None
    synopses: tuple[Synopsis, ...] = ()
    # Directors first, then the cast in billing order.
    credits: tuple[Member, ...] = ()
    score: float | None = None
    votes: int = 0
    original_language: str | None = None
    # The whole answer, kept as it came (FR-94).
    details: Mapping[str, object] | None = None


class ArtSource(Protocol):
    def art(self, title: Title) -> Art: ...
