from collections.abc import Sequence

import pytest

from nextwatch.data.embeddings import OllamaEmbedder, runs_here
from nextwatch.services.ports.embedder import EmbeddingFailed


def test_keywords_only_reach_a_model_on_this_computer() -> None:
    assert runs_here("http://localhost:11434")
    assert runs_here("http://127.0.0.1:11434")
    assert not runs_here("https://ollama.example.com")
    assert not runs_here("http://localhost.example.com:11434")


class Client:
    def __init__(self, failures: int = 0) -> None:
        self.failures = failures
        self.asked: list[str] = []

    def embed_query(self, text: str) -> list[float]:
        self.asked.append(text)
        if len(self.asked) <= self.failures:
            raise ConnectionError
        return [1.0]

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        self.asked.extend(texts)
        return [[1.0] for _ in texts]


def embedder(model: str, client: Client) -> OllamaEmbedder:
    built = OllamaEmbedder(model, "http://localhost:11434", 1)
    built._client = client  # type: ignore[assignment]
    return built


def test_each_model_is_written_to_as_its_card_asks() -> None:
    client = Client()

    embedder("embeddinggemma", client).query("grief")
    embedder("embeddinggemma", client).documents(["a film"])
    embedder("bge-m3", client).query("grief")

    assert client.asked == [
        "task: search result | query: grief",
        "title: none | text: a film",
        "grief",
    ]


def test_a_passing_failure_is_tried_again_and_a_lasting_one_reported() -> None:
    assert embedder("bge-m3", Client(failures=1)).query("x") == [1.0]
    with pytest.raises(EmbeddingFailed):
        embedder("bge-m3", Client(failures=2)).query("x")
