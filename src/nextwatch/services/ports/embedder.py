from collections.abc import Sequence
from typing import Protocol

Vector = Sequence[float]


class EmbeddingFailed(Exception):
    """The embedding model could not answer."""


class Embedder(Protocol):
    # Vectors of different models cannot be compared, so each is kept with its name.
    model: str

    def documents(self, texts: Sequence[str]) -> Sequence[Vector]: ...

    def query(self, text: str) -> Vector: ...
