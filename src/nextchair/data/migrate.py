"""Runs the Alembic migrations that ship inside the package."""

from alembic import command
from alembic.config import Config


def upgrade(database_url: str, revision: str = "head") -> None:
    config = Config()
    config.set_main_option("script_location", "nextchair.data:migrations")
    # Alembic reads % as interpolation, and a URL-encoded password contains it.
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    command.upgrade(config, revision)
