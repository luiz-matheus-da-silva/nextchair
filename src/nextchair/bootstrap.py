"""Composition root: the only module that chooses concrete classes."""

from sqlalchemy import create_engine

from nextchair.config import Settings
from nextchair.data import migrate
from nextchair.data.repositories.catalog import SqlCatalogWriter
from nextchair.services.ports.catalog import CatalogWriter


def upgrade_database(settings: Settings) -> None:
    migrate.upgrade(settings.database_url.get_secret_value())


def catalog_writer(settings: Settings) -> CatalogWriter:
    return SqlCatalogWriter(create_engine(settings.database_url.get_secret_value()))
