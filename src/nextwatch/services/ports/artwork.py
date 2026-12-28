from dataclasses import dataclass
from typing import Protocol

from nextwatch.domain.entities.title import Title


@dataclass(frozen=True, slots=True)
class Art:
    """Addresses of a title's images; None where there is none."""

    poster: str | None = None
    backdrop: str | None = None


class ArtSource(Protocol):
    def art(self, title: Title) -> Art: ...
