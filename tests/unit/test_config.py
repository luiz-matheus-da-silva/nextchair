import pytest
from pydantic import ValidationError

from nextwatch.config import Settings

URL = "postgresql+psycopg://user:s3cret@localhost:5432/nextwatch"


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)


def load() -> Settings:
    # A developer's local .env must not change the result of a test.
    return Settings(_env_file=None)


def test_reads_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", URL)

    assert load().database_url.get_secret_value() == URL


def test_fallback_is_an_ordered_chain(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", URL)
    monkeypatch.setenv("MODEL", "openrouter:a")
    monkeypatch.setenv("FALLBACK_MODEL", "google:b, ollama:c")

    assert load().model_chain == ("openrouter:a", "google:b", "ollama:c")


def test_database_url_is_required() -> None:
    with pytest.raises(ValidationError):
        load()


def test_secret_is_not_printed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", URL)

    assert "s3cret" not in repr(load())
