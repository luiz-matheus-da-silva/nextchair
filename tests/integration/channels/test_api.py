"""The HTTP API (FR-51) and accounts without a password (FR-56)."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from langgraph.checkpoint.memory import InMemorySaver
from sqlalchemy import Engine
from test_booking_flow import CATALOG, HAIRCUT_FRIDAY_2PM, NOW, ZONE, ScriptedModel

from fakes import FixedClock
from nextchair.agent.graph.serialization import state_serializer
from nextchair.agent.schemas.understanding import Intent, Understanding
from nextchair.bootstrap import build_api
from nextchair.data.repositories.catalog import SqlCatalogWriter


class Web:
    def __init__(self, engine: Engine) -> None:
        self.model = ScriptedModel()
        saver = InMemorySaver(serde=state_serializer())
        self.app = build_api(engine, ZONE, self.model, FixedClock(NOW), saver)

    def browser(self) -> TestClient:
        return TestClient(self.app)


@pytest.fixture
def web(engine: Engine) -> Iterator[Web]:
    SqlCatalogWriter(engine).save(CATALOG)
    yield Web(engine)


def test_a_new_account_is_remembered_by_the_browser(web: Web) -> None:
    browser = web.browser()

    created = browser.post("/account", json={"name": "Ana"})

    assert created.status_code == 201
    cookie = created.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert browser.get("/session").json()["name"] == "Ana"


def test_returns_to_an_account_by_its_id(web: Web) -> None:
    identifier = web.browser().post("/account", json={"name": "Ana"}).json()["id"]
    other = web.browser()

    assert other.put("/session", json={"id": identifier}).json()["name"] == "Ana"
    assert other.get("/session").json()["id"] == identifier


def test_an_unknown_id_is_not_turned_into_an_account(web: Web) -> None:
    reply = web.browser().put("/session", json={"id": str(uuid4())})

    assert reply.status_code == 404
    assert reply.headers["content-type"] == "application/problem+json"


@pytest.mark.parametrize("name", ["", "   ", "x" * 81])
def test_a_name_is_required_and_short(web: Web, name: str) -> None:
    assert web.browser().post("/account", json={"name": name}).status_code == 422


def test_nothing_without_an_account(web: Web) -> None:
    browser = web.browser()

    assert browser.get("/session").status_code == 401
    assert browser.get("/appointments").status_code == 401
    assert browser.post("/chat/messages", json={"text": "hi"}).status_code == 401


def test_books_through_the_chat_and_keeps_accounts_apart(web: Web) -> None:
    """AC-06."""
    ana, bruno = web.browser(), web.browser()
    ana.post("/account", json={"name": "Ana"})
    bruno.post("/account", json={"name": "Bruno"})
    web.model.replies.append(HAIRCUT_FRIDAY_2PM)

    question = ana.post("/chat/messages", json={"text": "haircut tomorrow at 2pm"}).json()["reply"]

    assert "Book it?" in question
    assert ana.get("/session").json()["pending"] == question
    assert bruno.get("/session").json()["pending"] is None
    assert "Booked" in ana.post("/chat/messages", json={"text": "yes"}).json()["reply"]
    assert ana.get("/appointments").json()[0]["service"] == "Haircut"
    assert bruno.get("/appointments").json() == []


def test_signing_out_forgets_the_account_in_this_browser(web: Web) -> None:
    browser = web.browser()
    browser.post("/account", json={"name": "Ana"})

    assert browser.delete("/session").status_code == 204
    assert browser.get("/session").status_code == 401


def test_a_long_message_is_refused_before_any_model(web: Web) -> None:
    browser = web.browser()
    browser.post("/account", json={"name": "Ana"})

    assert browser.post("/chat/messages", json={"text": "x" * 501}).status_code == 422


def test_only_local_host_names_are_served(web: Web) -> None:
    """A website that points its own name at this computer is refused."""
    reply = web.browser().get("/health", headers={"host": "evil.example"})

    assert reply.status_code == 400


def test_a_form_from_another_page_is_not_read_as_json(web: Web) -> None:
    reply = web.browser().post(
        "/account", content='{"name": "Eve"}', headers={"content-type": "text/plain"}
    )

    assert reply.status_code == 422


def test_refused_input_is_not_echoed(web: Web) -> None:
    reply = web.browser().post("/account", json={"name": "Ana", "secret": "do-not-repeat"})

    assert reply.headers["content-type"] == "application/problem+json"
    assert "do-not-repeat" not in reply.text


@pytest.mark.parametrize("greeting", ["Olá", "oi!", "Bom dia", "hello", "help", "what can you do?"])
def test_a_greeting_gets_the_first_steps_without_a_model(web: Web, greeting: str) -> None:
    """FR-57. The scripted model has no replies, so any call to it would fail."""
    browser = web.browser()
    browser.post("/account", json={"name": "Ana"})

    reply = browser.post("/chat/messages", json={"text": greeting}).json()["reply"]

    assert reply.startswith("Hello! I can help you")


def test_a_greeting_does_not_answer_a_waiting_question(web: Web) -> None:
    browser = web.browser()
    browser.post("/account", json={"name": "Ana"})
    web.model.replies.append(HAIRCUT_FRIDAY_2PM)
    browser.post("/chat/messages", json={"text": "haircut tomorrow at 2pm"})

    browser.post("/chat/messages", json={"text": "hello"})

    assert browser.get("/appointments").json() == []
    assert "Booked" in browser.post("/chat/messages", json={"text": "yes"}).json()["reply"]


@pytest.mark.parametrize("answer", ["i dont know", "I don't know", "the first one", "any"])
def test_no_preference_gets_the_next_free_times(web: Web, answer: str) -> None:
    """FR-58. Only the first message needs the model."""
    browser = web.browser()
    browser.post("/account", json={"name": "Ana"})
    web.model.replies.append(Understanding(intent=Intent.BOOK, service="Haircut"))
    browser.post("/chat/messages", json={"text": "only haircut"})

    reply = browser.post("/chat/messages", json={"text": answer}).json()["reply"]

    assert reply.startswith("The next free times are:")
    assert "1. " in reply and "Which one?" in reply
