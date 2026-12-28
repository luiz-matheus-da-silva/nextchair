"""Composition root: the only module that chooses concrete classes."""

from collections.abc import Iterator, Sequence
from contextlib import contextmanager

import uvicorn
from fastapi import FastAPI
from langgraph.checkpoint.base import BaseCheckpointSaver
from sqlalchemy import Engine, create_engine

from nextwatch.agent.conversation import Conversation
from nextwatch.agent.graph.builder import Nodes, build_graph
from nextwatch.agent.graph.serialization import state_serializer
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
from nextwatch.channels.api.app import Services, create_app
from nextwatch.config import Settings
from nextwatch.data import migrate
from nextwatch.data.checkpoints import create_checkpoint_tables, open_checkpointer
from nextwatch.data.unit_of_work import SqlUnitOfWork
from nextwatch.domain.entities.title import Title
from nextwatch.services.ports.clock import Clock, SystemClock
from nextwatch.services.use_cases.library import Library
from nextwatch.services.use_cases.memory import Memory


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


def model_client(settings: Settings) -> ModelClient:
    models = [build_structured_model(spec, settings) for spec in settings.model_chain]
    return FallbackModelClient(models, deadline=settings.model_timeout_seconds)


def build_services(
    engine: Engine,
    model: ModelClient,
    clock: Clock,
    checkpointer: BaseCheckpointSaver[str],
) -> Services:
    def unit_of_work() -> SqlUnitOfWork:
        return SqlUnitOfWork(engine)

    library = Library(unit_of_work)
    memory = Memory(unit_of_work, clock)
    app = App(library=library, memory=memory, model=model)
    nodes = Nodes(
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
    chat = Conversation(build_graph(nodes, checkpointer), clock)
    return Services(chat=chat, library=library, memory=memory)


@contextmanager
def open_app(settings: Settings) -> Iterator[Services]:
    url = settings.database_url.get_secret_value()
    model = model_client(settings)
    with open_checkpointer(url, state_serializer()) as checkpointer:
        yield build_services(create_engine(url), model, SystemClock(), checkpointer)


def build_api(
    engine: Engine,
    model: ModelClient,
    clock: Clock,
    checkpointer: BaseCheckpointSaver[str],
) -> FastAPI:
    return create_app(build_services(engine, model, clock, checkpointer))


def serve_api(settings: Settings, port: int) -> None:
    with open_app(settings) as services:
        # This computer only: accounts have no password.
        uvicorn.run(create_app(services), host="127.0.0.1", port=port)
