"""Search by meaning against a real pgvector database (FR-105, FR-106)."""

from collections.abc import Sequence
from dataclasses import replace

from sqlalchemy import Engine

from catalogue import ALL, ORBIT_AGAIN
from nextwatch.data.unit_of_work import SqlUnitOfWork
from nextwatch.services.ports.embedder import EmbeddingFailed, Vector
from nextwatch.services.use_cases.meaning import Meaning


class WordEmbedder:
    """Two directions: about isolation, or not."""

    model = "words"

    def __init__(self) -> None:
        self.down = False
        self.embedded = 0

    def documents(self, texts: Sequence[str]) -> Sequence[Vector]:
        self.embedded += len(texts)
        return [self._vector(text) for text in texts]

    def query(self, text: str) -> Vector:
        if self.down:
            raise EmbeddingFailed
        return self._vector(text)

    def _vector(self, text: str) -> Vector:
        return [1.0, 0.1] if "isolation" in text or "lonely" in text else [0.1, 1.0]


def seeded(engine: Engine) -> tuple[Meaning, WordEmbedder]:
    with SqlUnitOfWork(engine) as uow:
        uow.catalog.save(ALL)
        uow.commit()
    embedder = WordEmbedder()
    return Meaning(lambda: SqlUnitOfWork(engine), embedder), embedder


def test_the_closest_title_is_found_by_the_database(engine: Engine) -> None:
    meaning, _ = seeded(engine)
    meaning.embed([replace(t, description="isolation") if t == ORBIT_AGAIN else t for t in ALL])

    closeness = meaning.closeness("lonely")

    assert len(closeness) == len(ALL)
    assert max(closeness, key=closeness.__getitem__) == ORBIT_AGAIN.id


def test_only_new_or_changed_titles_are_embedded_again(engine: Engine) -> None:
    meaning, embedder = seeded(engine)

    assert meaning.embed(ALL) == len(ALL)
    assert meaning.embed(ALL) == 0
    assert meaning.embed([replace(ORBIT_AGAIN, description="other")]) == 1
    assert embedder.embedded == len(ALL) + 1


def test_without_the_embedding_model_nothing_is_compared(engine: Engine) -> None:
    meaning, embedder = seeded(engine)
    meaning.embed(ALL)
    embedder.down = True

    assert meaning.closeness("lonely") == {}
