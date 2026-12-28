"""FR-80 to FR-84."""

from dataclasses import replace
from datetime import datetime, timedelta

from fastapi.testclient import TestClient
from langgraph.checkpoint.memory import InMemorySaver
from sqlalchemy import Engine
from test_api import browser  # noqa: F401
from test_conversation import NOW, Chat, ScriptedModel, chat, picks, says  # noqa: F401

from catalogue import ALL, ORBIT
from nextwatch.agent.graph.serialization import state_serializer
from nextwatch.agent.replies import starters
from nextwatch.agent.schemas.understanding import Intent
from nextwatch.agent.texts import GENRES, TEXTS
from nextwatch.bootstrap import build_api
from nextwatch.data.unit_of_work import SqlUnitOfWork
from nextwatch.domain.entities.title import Synopsis
from nextwatch.domain.value_objects.language import Language


def test_every_text_exists_in_every_language() -> None:
    for key, forms in (TEXTS | GENRES).items():
        assert len(forms) == len(Language) and all(forms), key


def test_options_do_not_collide_within_a_language() -> None:
    for language in Language:
        labels = [o.label for o in starters(language)]
        assert len(set(labels)) == len(labels)


def test_a_sentence_in_another_language_is_answered_in_it(chat: Chat) -> None:  # noqa: F811
    reply = chat.send("me recomienda algo", says(Intent.UNCLEAR, language="es"))

    assert reply.text.startswith("No estoy seguro")
    assert "Recomienda una película" in reply.options
    # An option is read by code, and keeps the language it was offered in.
    assert chat.send("Mi lista").text == "Tu lista está vacía."


def test_one_word_does_not_change_the_language(chat: Chat) -> None:  # noqa: F811
    reply = chat.send("ok", says(Intent.UNCLEAR, language="pt"))

    assert reply.text.startswith("I am not sure")


def test_the_account_language_words_pages_and_names(
    engine: Engine,
    browser: TestClient,  # noqa: F811
) -> None:
    with SqlUnitOfWork(engine) as uow:
        uow.catalog.save([replace(ORBIT, name_pt="Órbita") if t == ORBIT else t for t in ALL])
        uow.commit()
    created = browser.post("/account", json={"name": "Rita", "language": "pt"}).json()

    assert created["language"] == "pt" and created["last"]["reply"].startswith("Recomendo")
    assert browser.get("/titles", params={"q": "orbita"}).json()["items"][0]["name"] == "Órbita"
    assert browser.get("/titles", params={"q": "orbit"}).json()["items"][0]["name"] == "Órbita"
    browser.put("/titles/Q5/review", json={"stars": 5})
    reason = browser.get("/home").json()["pick"]["reason"]
    assert reason == "Porque você deu 5 estrelas para Órbita"
    assert browser.put("/account/language", json={"language": "fr"}).status_code == 422
    assert browser.put("/account/language", json={"language": "es"}).status_code == 204
    assert browser.get("/session").json()["language"] == "es"


class _TickingClock:
    """Each look is a minute later, so that two saves have an order."""

    def __init__(self) -> None:
        self._moment = NOW

    def now(self) -> datetime:
        self._moment += timedelta(minutes=1)
        return self._moment


def test_the_watchlist_lists_the_last_saved_first(engine: Engine) -> None:
    """FR-77."""
    with SqlUnitOfWork(engine) as uow:
        uow.catalog.save(ALL)
        uow.commit()
    saver = InMemorySaver(serde=state_serializer())
    client = TestClient(build_api(engine, ScriptedModel(), _TickingClock(), saver))
    client.post("/account", json={"name": "Rita"})
    client.put("/titles/Q1/watchlist")
    client.put("/titles/Q5/watchlist")

    assert [t["id"] for t in client.get("/watchlist").json()] == ["Q5", "Q1"]


def test_the_synopsis_is_in_the_language_or_english(
    engine: Engine,
    browser: TestClient,  # noqa: F811
) -> None:
    """FR-79."""
    english = Synopsis(Language.EN, "A ship drifts.", "https://en.wikipedia.org/wiki/Orbit")
    with SqlUnitOfWork(engine) as uow:
        uow.catalog.save([replace(t, synopses=(english,)) if t == ORBIT else t for t in ALL])
        uow.commit()
    browser.post("/account", json={"name": "Rita", "language": "pt"})

    detail = browser.get("/titles/Q5").json()

    assert (detail["synopsis"], detail["synopsis_url"]) == (english.text, english.url)
    assert browser.get("/titles/Q1").json()["synopsis"] is None
