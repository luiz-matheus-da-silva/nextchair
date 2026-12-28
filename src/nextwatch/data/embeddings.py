"""Embeddings from a model served by Ollama on this computer (FR-105)."""

from collections.abc import Callable, Sequence
from urllib.parse import urlsplit

from langchain_ollama import OllamaEmbeddings

from nextwatch.services.ports.embedder import EmbeddingFailed, Vector

ATTEMPTS = 2
# Loading the model takes seconds, so Ollama is asked to keep it between requests (NFR-04).
KEEP_ALIVE_SECONDS = 3600
LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})
TASK = "Find films and series that match a subject or mood"
# How each model card asks a query and a document to be written. bge-m3 asks for nothing.
PROMPTS = {
    "embeddinggemma": ("task: search result | query: ", "title: none | text: "),
    "qwen3-embedding": (f"Instruct: {TASK}\nQuery:", ""),
}


def runs_here(url: str) -> bool:
    """Keywords may only reach a model on this computer (FR-71)."""
    return urlsplit(url).hostname in LOCAL_HOSTS


class OllamaEmbedder:
    def __init__(self, model: str, base_url: str, seconds: float) -> None:
        self.model = model
        self._query, self._document = PROMPTS.get(model.partition(":")[0], ("", ""))
        self._client = OllamaEmbeddings(
            model=model,
            base_url=base_url,
            keep_alive=KEEP_ALIVE_SECONDS,
            client_kwargs={"timeout": seconds},
        )

    def documents(self, texts: Sequence[str]) -> Sequence[Vector]:
        prompted = [self._document + text for text in texts]
        return self._ask(lambda: self._client.embed_documents(prompted))

    def query(self, text: str) -> Vector:
        return self._ask(lambda: self._client.embed_query(self._query + text))

    def _ask[T](self, call: Callable[[], T]) -> T:
        # A passing failure is tried once more (NFR-10): asking again changes nothing.
        for _ in range(ATTEMPTS):
            try:
                return call()
            except Exception:  # The client has no common base exception.
                pass
        raise EmbeddingFailed
