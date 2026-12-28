"""Composition root: the only module that chooses concrete classes."""

import logging
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import timedelta
from typing import Any

import uvicorn
from fastapi import FastAPI
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph.state import CompiledStateGraph
from sqlalchemy import Engine, create_engine

from nextwatch.agent.conversation import Conversation
from nextwatch.agent.graph.builder import Nodes, build_graph
from nextwatch.agent.graph.serialization import state_serializer
from nextwatch.agent.graph.state import Session
from nextwatch.agent.llm.client import FallbackModelClient
from nextwatch.agent.llm.factory import build_structured_model
from nextwatch.agent.nodes.context import App
from nextwatch.agent.nodes.memory import Erase, SaveTaste, ShowTaste, Undo
from nextwatch.agent.nodes.read import ReadShortcut
from nextwatch.agent.nodes.recommend import Recommend
from nextwatch.agent.nodes.titles import Titles
from nextwatch.agent.nodes.understand import Understand
from nextwatch.agent.nodes.welcome import Welcome
from nextwatch.agent.ports.model import ModelClient
from nextwatch.agent.reviews import Reviews
from nextwatch.agent.summaries import Summarizer
from nextwatch.channels.api.app import Services, create_app
from nextwatch.config import Settings
from nextwatch.data import migrate
from nextwatch.data.checkpoints import create_checkpoint_tables, open_checkpointer
from nextwatch.data.embeddings import OllamaEmbedder, runs_here
from nextwatch.data.mymemory import MyMemory
from nextwatch.data.tmdb import Tmdb
from nextwatch.data.unit_of_work import SqlUnitOfWork
from nextwatch.domain.entities.title import Title
from nextwatch.domain.value_objects.ids import UserId
from nextwatch.observability import configure_logging
from nextwatch.services.ports.clock import Clock, SystemClock
from nextwatch.services.ports.embedder import Embedder, EmbeddingFailed
from nextwatch.services.ports.translator import Translator
from nextwatch.services.use_cases.artwork import fetch_artwork
from nextwatch.services.use_cases.library import Library
from nextwatch.services.use_cases.meaning import Meaning
from nextwatch.services.use_cases.memory import Memory
from nextwatch.services.use_cases.translation import ReviewTranslations

logger = logging.getLogger(__name__)


def upgrade_database(settings: Settings) -> None:
    url = settings.database_url.get_secret_value()
    migrate.upgrade(url)
    create_checkpoint_tables(url)


def seed(settings: Settings, titles: Sequence[Title]) -> int:
    engine = create_engine(settings.database_url.get_secret_value())
    with SqlUnitOfWork(engine) as uow:
        uow.catalog.save(titles)
        uow.commit()
    return len(titles)


def posters(settings: Settings, max_age: timedelta) -> int:
    if not settings.tmdb_api_token:
        raise SystemExit("Set TMDB_API_TOKEN in .env first. See .env.example.")
    engine = create_engine(settings.database_url.get_secret_value())
    return fetch_artwork(Tmdb(settings.tmdb_api_token), lambda: SqlUnitOfWork(engine), max_age)


def embedder(settings: Settings) -> Embedder | None:
    if not settings.embedding_model:
        return None
    if not runs_here(settings.ollama_base_url):
        logger.warning("search by meaning is off: Ollama is not on this computer (FR-71)")
        return None
    return OllamaEmbedder(
        settings.embedding_model, settings.ollama_base_url, settings.model_timeout_seconds
    )


def embed_catalogue(settings: Settings) -> int:
    model = embedder(settings)
    if model is None:
        raise SystemExit("Set EMBEDDING_MODEL and a local OLLAMA_BASE_URL first.")
    engine = create_engine(settings.database_url.get_secret_value())

    def unit_of_work() -> SqlUnitOfWork:
        return SqlUnitOfWork(engine)

    try:
        return Meaning(unit_of_work, model).embed(Library(unit_of_work).titles())
    except EmbeddingFailed:
        raise SystemExit(
            f"Ollama did not answer. Run: ollama pull {settings.embedding_model}"
        ) from None


def model_client(settings: Settings) -> ModelClient:
    models = [build_structured_model(spec, settings) for spec in settings.model_chain]
    return FallbackModelClient(models, deadline=settings.model_timeout_seconds)


def build_services(
    engine: Engine,
    model: ModelClient,
    clock: Clock,
    checkpointer: BaseCheckpointSaver[str],
    translator: Translator | None = None,
    embeddings: Embedder | None = None,
) -> Services:
    def unit_of_work() -> SqlUnitOfWork:
        return SqlUnitOfWork(engine)

    library = Library(unit_of_work)
    memory = Memory(unit_of_work, clock)
    meaning = Meaning(unit_of_work, embeddings)
    nodes = _nodes(App(library=library, memory=memory, model=model, meaning=meaning))
    chat = Conversation(build_graph(nodes, checkpointer), clock, Summarizer(model))
    return Services(
        chat=chat,
        library=library,
        memory=memory,
        translations=ReviewTranslations(unit_of_work, translator or MyMemory()),
        reviews=Reviews(memory, model),
    )


def _nodes(app: App) -> Nodes:
    return Nodes(
        read=ReadShortcut(),
        understand=Understand(app),
        save_taste=SaveTaste(app),
        recommend=Recommend(app),
        titles=Titles(app),
        show_taste=ShowTaste(app),
        erase=Erase(app),
        undo=Undo(app),
        welcome=Welcome(),
    )


def studio_graph(settings: Settings, user_id: UserId) -> CompiledStateGraph[Any, Any, Any, Any]:
    """The same graph for LangGraph Studio (FR-53), whose server stores the history itself."""
    engine = create_engine(settings.database_url.get_secret_value())

    def unit_of_work() -> SqlUnitOfWork:
        return SqlUnitOfWork(engine)

    library = Library(unit_of_work)
    memory = Memory(unit_of_work, SystemClock())
    memory.register(user_id, "Studio")
    meaning = Meaning(unit_of_work, embedder(settings))
    app = App(library=library, memory=memory, model=model_client(settings), meaning=meaning)
    return build_graph(_nodes(app), None, default_session=Session(user_id=user_id))


@contextmanager
def open_app(settings: Settings) -> Iterator[Services]:
    url = settings.database_url.get_secret_value()
    model = model_client(settings)
    with open_checkpointer(url, state_serializer()) as checkpointer:
        yield build_services(
            create_engine(url), model, SystemClock(), checkpointer, embeddings=embedder(settings)
        )


def build_api(
    engine: Engine,
    model: ModelClient,
    clock: Clock,
    checkpointer: BaseCheckpointSaver[str],
    translator: Translator | None = None,
) -> FastAPI:
    return create_app(build_services(engine, model, clock, checkpointer, translator))


def serve_api(settings: Settings, port: int) -> None:
    with open_app(settings) as services:
        # This computer only: accounts have no password.
        configure_logging()
        uvicorn.run(create_app(services), host="127.0.0.1", port=port)
