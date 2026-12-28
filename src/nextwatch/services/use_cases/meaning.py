"""Embedding the catalogue and comparing a request with it (FR-105, FR-106)."""

import hashlib
import logging
from collections.abc import Mapping, Sequence

from nextwatch.domain.entities.title import Title
from nextwatch.domain.rules.meaning import title_text
from nextwatch.domain.value_objects.ids import TitleId
from nextwatch.services.ports.embedder import Embedder, EmbeddingFailed
from nextwatch.services.ports.unit_of_work import UnitOfWorkFactory

# Kept after each batch, so that an interrupted run resumes where it stopped.
BATCH = 32

logger = logging.getLogger(__name__)


class Meaning:
    def __init__(self, unit_of_work: UnitOfWorkFactory, embedder: Embedder | None) -> None:
        self._unit_of_work = unit_of_work
        self._embedder = embedder

    def embed(self, titles: Sequence[Title]) -> int:
        """Embed the titles that are new or whose text changed. Returns how many."""
        if not self._embedder:
            return 0
        model = self._embedder.model
        with self._unit_of_work() as uow:
            done = uow.catalog.embedded(model)
        texts = {t.id: title_text(t) for t in titles}
        pending = [i for i, text in texts.items() if done.get(i) != _digest(text)]
        for start in range(0, len(pending), BATCH):
            batch = pending[start : start + BATCH]
            vectors = self._embedder.documents([texts[i] for i in batch])
            with self._unit_of_work() as uow:
                uow.catalog.save_embeddings(
                    model,
                    {
                        i: (_digest(texts[i]), vector)
                        for i, vector in zip(batch, vectors, strict=True)
                    },
                )
                uow.commit()
        return len(pending)

    def closeness(self, request: str) -> Mapping[TitleId, float]:
        """How close each title is to the request. Empty when that cannot be known (FR-106)."""
        if not self._embedder or not request:
            return {}
        try:
            vector = self._embedder.query(request)
        except EmbeddingFailed:
            logger.warning("embedding unavailable: ranking without meaning")
            return {}
        with self._unit_of_work() as uow:
            return uow.catalog.closeness(self._embedder.model, vector)


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()
