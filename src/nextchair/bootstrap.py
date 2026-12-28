"""Composition root: the only module that chooses concrete classes."""

from zoneinfo import ZoneInfo

from langgraph.checkpoint.memory import InMemorySaver
from sqlalchemy import Engine, create_engine

from nextchair.agent.conversation import Conversation
from nextchair.agent.graph.builder import build_graph
from nextchair.agent.graph.serialization import state_serializer
from nextchair.agent.llm.client import FallbackModelClient
from nextchair.agent.llm.factory import build_chat_model
from nextchair.agent.nodes.collect import CollectDetails
from nextchair.agent.nodes.commit import Commit
from nextchair.agent.nodes.confirm import Confirm
from nextchair.agent.nodes.find_slots import FindSlots
from nextchair.agent.nodes.understand import Understand
from nextchair.agent.ports.model import ModelClient
from nextchair.channels.cli.demo import DemoLoader
from nextchair.config import Settings
from nextchair.data import migrate
from nextchair.data.repositories.catalog import SqlCatalogWriter
from nextchair.data.unit_of_work import SqlUnitOfWork
from nextchair.services.ports.catalog import CatalogWriter
from nextchair.services.ports.clock import Clock, SystemClock
from nextchair.services.use_cases.availability import Availability
from nextchair.services.use_cases.book import BookAppointment
from nextchair.services.use_cases.cancel import CancelAppointment
from nextchair.services.use_cases.customers import Customers


def upgrade_database(settings: Settings) -> None:
    migrate.upgrade(settings.database_url.get_secret_value())


def catalog_writer(settings: Settings) -> CatalogWriter:
    return SqlCatalogWriter(create_engine(settings.database_url.get_secret_value()))


def model_client(settings: Settings) -> ModelClient:
    specs = (settings.model, settings.fallback_model)
    return FallbackModelClient([build_chat_model(spec, settings) for spec in specs if spec])


def build_conversation(
    engine: Engine, zone: ZoneInfo, model: ModelClient, clock: Clock
) -> Conversation:
    def unit_of_work() -> SqlUnitOfWork:
        return SqlUnitOfWork(engine, zone)

    availability = Availability(unit_of_work, clock, zone)
    customers = Customers(unit_of_work, clock)
    graph = build_graph(
        understand=Understand(model, availability.catalog, clock, zone),
        collect=CollectDetails(availability, customers, zone),
        find=FindSlots(availability, customers, zone),
        confirm=Confirm(availability, zone),
        commit=Commit(BookAppointment(unit_of_work, clock, zone), availability, zone),
        # Lost on restart. T30 replaces it with PostgreSQL (FR-40).
        checkpointer=InMemorySaver(serde=state_serializer()),
    )
    return Conversation(graph)


def build_demo_loader(engine: Engine, zone: ZoneInfo, clock: Clock) -> DemoLoader:
    def unit_of_work() -> SqlUnitOfWork:
        return SqlUnitOfWork(engine, zone)

    return DemoLoader(
        customers=Customers(unit_of_work, clock),
        availability=Availability(unit_of_work, clock, zone),
        book=BookAppointment(unit_of_work, clock, zone),
        cancel=CancelAppointment(unit_of_work, clock),
        clock=clock,
        zone=zone,
    )


def demo_loader(settings: Settings) -> DemoLoader:
    engine = create_engine(settings.database_url.get_secret_value())
    return build_demo_loader(engine, settings.shop_timezone, SystemClock())
