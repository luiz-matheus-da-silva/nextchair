"""Composition root: the only module that chooses concrete classes."""

from sqlalchemy import create_engine

from nextchair.agent.llm.client import FallbackModelClient
from nextchair.agent.llm.factory import build_chat_model
from nextchair.agent.ports.model import ModelClient
from nextchair.config import Settings
from nextchair.data import migrate
from nextchair.data.repositories.catalog import SqlCatalogWriter
from nextchair.services.ports.catalog import CatalogWriter


def upgrade_database(settings: Settings) -> None:
    migrate.upgrade(settings.database_url.get_secret_value())


def catalog_writer(settings: Settings) -> CatalogWriter:
    return SqlCatalogWriter(create_engine(settings.database_url.get_secret_value()))


def model_client(settings: Settings) -> ModelClient:
    specs = (settings.model, settings.fallback_model)
    return FallbackModelClient([build_chat_model(spec, settings) for spec in specs if spec])
