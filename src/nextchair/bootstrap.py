"""Composition root: the only module that chooses concrete classes."""

from collections.abc import Iterator
from contextlib import contextmanager
from zoneinfo import ZoneInfo

import uvicorn
from fastapi import FastAPI
from langgraph.checkpoint.base import BaseCheckpointSaver
from sqlalchemy import Engine, create_engine

from nextchair.agent.conversation import Conversation
from nextchair.agent.graph.builder import Nodes, build_graph
from nextchair.agent.graph.serialization import state_serializer
from nextchair.agent.llm.client import FallbackModelClient
from nextchair.agent.llm.factory import build_structured_model
from nextchair.agent.nodes.context import Shop
from nextchair.agent.nodes.gather.collect import CollectDetails
from nextchair.agent.nodes.gather.find_slots import FindSlots
from nextchair.agent.nodes.gather.select_appointment import SelectAppointment
from nextchair.agent.nodes.info.answer import Answer
from nextchair.agent.nodes.info.list_appointments import ListAppointments
from nextchair.agent.nodes.info.repeat import Repeat
from nextchair.agent.nodes.profile.commit import CommitProfile
from nextchair.agent.nodes.profile.confirm import ConfirmProfile
from nextchair.agent.nodes.profile.update import UpdateProfile
from nextchair.agent.nodes.understand import Understand
from nextchair.agent.nodes.write.commit import CommitBooking, CommitCancel, CommitReschedule
from nextchair.agent.nodes.write.confirm import Confirm
from nextchair.agent.ports.model import ModelClient
from nextchair.channels.api.app import Services, create_app
from nextchair.channels.cli.demo import DemoLoader
from nextchair.config import Settings
from nextchair.data import migrate
from nextchair.data.checkpoints import create_checkpoint_tables, open_checkpointer
from nextchair.data.repositories.catalog import SqlCatalogWriter
from nextchair.data.unit_of_work import SqlUnitOfWork
from nextchair.services.ports.catalog import CatalogWriter
from nextchair.services.ports.clock import Clock, SystemClock
from nextchair.services.use_cases.availability import Availability
from nextchair.services.use_cases.book import BookAppointment
from nextchair.services.use_cases.cancel import CancelAppointment
from nextchair.services.use_cases.customers import Customers
from nextchair.services.use_cases.list_upcoming import ListUpcomingAppointments
from nextchair.services.use_cases.profiles import Profiles
from nextchair.services.use_cases.reschedule import RescheduleAppointment


def upgrade_database(settings: Settings) -> None:
    url = settings.database_url.get_secret_value()
    migrate.upgrade(url)
    create_checkpoint_tables(url)


def catalog_writer(settings: Settings) -> CatalogWriter:
    return SqlCatalogWriter(create_engine(settings.database_url.get_secret_value()))


def model_client(settings: Settings) -> ModelClient:
    models = [build_structured_model(spec, settings) for spec in settings.model_chain]
    return FallbackModelClient(models, deadline=settings.model_timeout_seconds)


def build_conversation(
    engine: Engine,
    zone: ZoneInfo,
    model: ModelClient,
    clock: Clock,
    checkpointer: BaseCheckpointSaver[str],
) -> Conversation:
    def unit_of_work() -> SqlUnitOfWork:
        return SqlUnitOfWork(engine, zone)

    availability = Availability(unit_of_work, clock, zone)
    customers = Customers(unit_of_work, clock)
    upcoming = ListUpcomingAppointments(unit_of_work, clock)
    profiles = Profiles(unit_of_work, clock)
    shop = Shop(availability, customers, profiles, upcoming, clock, zone)
    nodes = Nodes(
        understand=Understand(model, availability.catalog, clock, zone),
        collect=CollectDetails(shop),
        find=FindSlots(shop),
        select=SelectAppointment(shop),
        answer=Answer(shop),
        list_appointments=ListAppointments(shop),
        repeat=Repeat(),
        update_profile=UpdateProfile(shop),
        confirm_profile=ConfirmProfile(shop),
        commit_profile=CommitProfile(shop),
        confirm=Confirm(shop),
        book=CommitBooking(shop, BookAppointment(unit_of_work, clock, zone)),
        reschedule=CommitReschedule(shop, RescheduleAppointment(unit_of_work, clock, zone)),
        cancel=CommitCancel(shop, CancelAppointment(unit_of_work, clock)),
    )
    return Conversation(build_graph(nodes, checkpointer), clock)


@contextmanager
def open_conversation(settings: Settings) -> Iterator[Conversation]:
    url = settings.database_url.get_secret_value()
    model = model_client(settings)
    with open_checkpointer(url, state_serializer()) as checkpointer:
        yield build_conversation(
            create_engine(url), settings.shop_timezone, model, SystemClock(), checkpointer
        )


def build_api(
    engine: Engine,
    zone: ZoneInfo,
    model: ModelClient,
    clock: Clock,
    checkpointer: BaseCheckpointSaver[str],
) -> FastAPI:
    def unit_of_work() -> SqlUnitOfWork:
        return SqlUnitOfWork(engine, zone)

    return create_app(
        Services(
            chat=build_conversation(engine, zone, model, clock, checkpointer),
            customers=Customers(unit_of_work, clock),
            profiles=Profiles(unit_of_work, clock),
            upcoming=ListUpcomingAppointments(unit_of_work, clock),
            availability=Availability(unit_of_work, clock, zone),
        )
    )


def serve_api(settings: Settings, port: int) -> None:
    url = settings.database_url.get_secret_value()
    model = model_client(settings)
    with open_checkpointer(url, state_serializer()) as checkpointer:
        app = build_api(
            create_engine(url), settings.shop_timezone, model, SystemClock(), checkpointer
        )
        # This computer only: accounts have no password.
        uvicorn.run(app, host="127.0.0.1", port=port)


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
