from dataclasses import replace
from pathlib import Path

from sqlalchemy import Engine, text

from nextchair.channels.cli.seed_file import read_catalog
from nextchair.data.repositories.catalog import SqlCatalogWriter
from nextchair.domain.value_objects.money import Money

SEED = Path(__file__).parents[3] / "seed" / "shop.toml"


def count(engine: Engine, table: str) -> int:
    with engine.connect() as connection:
        return int(connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one())


def test_seeding_twice_creates_no_duplicates(engine: Engine) -> None:
    catalog = read_catalog(SEED)
    writer = SqlCatalogWriter(engine)

    writer.save(catalog)
    writer.save(catalog)

    assert count(engine, "service") == len(catalog.services)
    assert count(engine, "professional") == len(catalog.professionals)
    assert count(engine, "working_hours") == len(catalog.working_hours)


def test_seeding_again_applies_changes(engine: Engine) -> None:
    catalog = read_catalog(SEED)
    writer = SqlCatalogWriter(engine)
    writer.save(catalog)
    first = replace(catalog.services[0], price=Money(9900, "BRL"), active=False)

    writer.save(replace(catalog, services=(first, *catalog.services[1:])))

    with engine.connect() as connection:
        row = connection.execute(
            text("SELECT price_cents, active FROM service WHERE id = :id"), {"id": first.id}
        ).one()
    assert tuple(row) == (9900, False)
