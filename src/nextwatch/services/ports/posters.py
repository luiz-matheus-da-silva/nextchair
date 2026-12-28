from typing import Protocol

from nextwatch.domain.entities.title import Kind


class PosterSource(Protocol):
    def poster_path(self, kind: Kind, tmdb_id: int) -> str | None:
        """The path of a title's poster, or None when it has none."""
        ...
