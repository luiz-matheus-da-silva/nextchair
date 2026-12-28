"""The HTTP API (FR-02, FR-51)."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from langgraph.checkpoint.memory import InMemorySaver
from sqlalchemy import Engine
from test_conversation import NOW, ScriptedModel

from catalogue import ALL
from fakes import FixedClock
from nextwatch.agent.graph.serialization import state_serializer
from nextwatch.bootstrap import build_api
from nextwatch.data.unit_of_work import SqlUnitOfWork


@pytest.fixture
def browser(engine: Engine) -> Iterator[TestClient]:
    with SqlUnitOfWork(engine) as uow:
        uow.catalog.save(ALL)
        uow.commit()
    saver = InMemorySaver(serde=state_serializer())
    yield TestClient(build_api(engine, ScriptedModel(), FixedClock(NOW), saver))


def test_accounts(browser: TestClient) -> None:
    assert browser.get("/session").status_code == 401
    created = browser.post("/account", json={"name": "Rita"})

    assert created.status_code == 201
    assert "httponly" in created.headers["set-cookie"].lower()
    assert browser.get("/session").json()["name"] == "Rita"
    assert browser.put("/session", json={"id": str(uuid4())}).status_code == 404


def test_a_shortcut_returns_a_reply_and_options(browser: TestClient) -> None:
    browser.post("/account", json={"name": "Rita"})

    answer = browser.post("/chat/messages", json={"text": "My watchlist"}).json()

    assert answer["reply"] == "Your watchlist is empty."
    assert "Recommend a movie" in answer["options"]
    assert browser.get("/session").json()["last"] == answer
    assert browser.get("/watchlist").json() == []


def test_refuses_other_hosts_and_long_or_unknown_input(browser: TestClient) -> None:
    assert browser.get("/health", headers={"host": "evil.example"}).status_code == 400
    browser.post("/account", json={"name": "Rita"})
    assert browser.post("/chat/messages", json={"text": "x" * 501}).status_code == 422
    reply = browser.post("/account", json={"name": "a", "secret": "do-not-repeat"})
    assert reply.headers["content-type"] == "application/problem+json"
    assert "do-not-repeat" not in reply.text
