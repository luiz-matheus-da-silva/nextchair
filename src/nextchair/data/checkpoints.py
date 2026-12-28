"""Conversation history in PostgreSQL (FR-40). The checkpointer library owns these tables."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.checkpoint.serde.base import SerializerProtocol
from psycopg import Connection
from psycopg.rows import DictRow, dict_row
from psycopg_pool import ConnectionPool
from sqlalchemy import make_url

# The saver reads columns by name, and its table setup cannot run inside a transaction.
CONNECTION_OPTIONS: dict[str, Any] = {
    "autocommit": True,
    "row_factory": dict_row,
    "prepare_threshold": 0,
}


def _conninfo(database_url: str) -> str:
    # The setting names a SQLAlchemy driver, which psycopg itself does not understand.
    url = make_url(database_url).set(drivername="postgresql")
    return url.render_as_string(hide_password=False)


@contextmanager
def open_checkpointer(database_url: str, serializer: SerializerProtocol) -> Iterator[PostgresSaver]:
    pool: ConnectionPool[Connection[DictRow]] = ConnectionPool(
        _conninfo(database_url), kwargs=CONNECTION_OPTIONS, open=False
    )
    # Fails at start-up, not in the middle of a conversation, if the database is unreachable.
    pool.open(wait=True)
    try:
        yield PostgresSaver(pool, serde=serializer)
    finally:
        pool.close()


def create_checkpoint_tables(database_url: str) -> None:
    """Safe to run again: the library records which of its own migrations were applied."""
    with Connection.connect(_conninfo(database_url), **CONNECTION_OPTIONS) as connection:
        PostgresSaver(connection).setup()
