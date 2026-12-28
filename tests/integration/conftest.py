from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, create_engine, text
from testcontainers.community.postgres import PostgresContainer

from nextwatch.data.migrate import upgrade


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    with PostgresContainer("pgvector/pgvector:pg17-trixie", driver="psycopg") as postgres:
        url = postgres.get_connection_url()
        upgrade(url)
        yield url


@pytest.fixture
def engine(database_url: str) -> Iterator[Engine]:
    engine = create_engine(database_url)
    yield engine
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE app_user, title, person CASCADE"))
    engine.dispose()
