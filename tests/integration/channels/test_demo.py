from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from pydantic import ValidationError
from sqlalchemy import Engine, text

from fakes import FixedClock
from nextchair.bootstrap import build_demo_loader
from nextchair.channels.cli.demo import read_demo
from nextchair.channels.cli.seed_file import read_catalog
from nextchair.data.repositories.catalog import SqlCatalogWriter

ZONE = ZoneInfo("America/Sao_Paulo")
SEED = Path(__file__).parents[3] / "seed"
TABLES = (
    "customer",
    "customer_profile",
    "service",
    "professional",
    "professional_service",
    "working_hours",
    "appointment",
)


def counts(engine: Engine) -> dict[str, int]:
    with engine.connect() as connection:
        return {
            table: int(connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one())
            for table in TABLES
        }


# Loading on any weekday must work, because appointment days are relative.
@pytest.mark.parametrize("today", [4, 7, 9, 10])
def test_demo_fills_every_table_and_can_be_repeated(engine: Engine, today: int) -> None:
    SqlCatalogWriter(engine).save(read_catalog(SEED / "shop.toml"))
    load = build_demo_loader(engine, ZONE, FixedClock(datetime(2027, 1, today, 10, tzinfo=ZONE)))
    demo = read_demo(SEED / "demo.toml")

    load(demo)
    first = counts(engine)
    load(demo)

    assert counts(engine) == first
    assert all(first.values()), first
    assert first["appointment"] == sum(len(c.appointments) for c in demo.customers)


def test_invalid_demo_file_is_rejected(tmp_path: Path) -> None:
    bad = tmp_path / "demo.toml"
    bad.write_text('[[customers]]\nname = " "\nage = 3\n', encoding="utf-8")

    with pytest.raises(ValidationError):
        read_demo(bad)
