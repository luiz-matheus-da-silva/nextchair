from zoneinfo import ZoneInfo

import pytest
from pydantic import ValidationError

from nextchair.config import Settings

URL = "postgresql+psycopg://user:s3cret@localhost:5432/nextchair"


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("SHOP_TIMEZONE", raising=False)


def load() -> Settings:
    # A developer's local .env must not change the result of a test.
    return Settings(_env_file=None)


def test_reads_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", URL)
    monkeypatch.setenv("SHOP_TIMEZONE", "Europe/Lisbon")

    settings = load()

    assert settings.database_url.get_secret_value() == URL
    assert settings.shop_timezone == ZoneInfo("Europe/Lisbon")


def test_default_timezone(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", URL)

    assert load().shop_timezone == ZoneInfo("America/Sao_Paulo")


def test_database_url_is_required() -> None:
    with pytest.raises(ValidationError):
        load()


def test_unknown_timezone_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", URL)
    monkeypatch.setenv("SHOP_TIMEZONE", "Mars/Olympus")

    with pytest.raises(ValidationError):
        load()


def test_secret_is_not_printed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", URL)

    assert "s3cret" not in repr(load())
