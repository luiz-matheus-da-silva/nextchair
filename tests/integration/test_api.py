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


def test_reviews_change_what_is_recommended(engine: Engine, browser: TestClient) -> None:
    """AC-08: and the model is asked only to read the written text."""
    browser.post("/account", json={"name": "Rita"})
    assert browser.get("/recommendations").json()["personal"] is False

    saved = browser.put("/titles/Q5/review", json={"stars": 5, "text": ""})
    found = browser.get("/recommendations").json()

    assert saved.json()["review"]["stars"] == 5
    assert saved.json()["verdict"] == "liked"
    assert found["personal"] and found["reviews"] == 1
    assert found["items"][0]["name"] == "Orbit Returns"
    assert found["items"][0]["reason"] == "Because you gave Orbit 5 stars"
    assert browser.delete("/titles/Q5/review").status_code == 204
    assert browser.get("/titles/Q5").json()["review"] is None


def test_browsing_pages_through_the_catalogue(browser: TestClient) -> None:
    browser.post("/account", json={"name": "Rita"})

    first = browser.get("/titles", params={"limit": 3}).json()
    second = browser.get("/titles", params={"limit": 3, "cursor": first["next_cursor"]}).json()
    orbit = browser.get("/titles", params={"q": "orbit"}).json()
    series = browser.get("/titles", params={"kind": "series"}).json()

    assert first["total"] == 7
    assert [t["name"] for t in first["items"]] == ["Orbit", "Big Laugh", "The Chase"]
    assert not {t["id"] for t in first["items"]} & {t["id"] for t in second["items"]}
    assert [t["name"] for t in orbit["items"]] == ["Orbit", "Orbit Returns"]
    assert [t["name"] for t in series["items"]] == ["Night Case"]
    assert "comedy" in browser.get("/titles/facets").json()["genres"]


def test_the_catalogue_needs_an_account_and_checks_input(browser: TestClient) -> None:
    assert browser.get("/titles").status_code == 401
    browser.post("/account", json={"name": "Rita"})

    assert browser.put("/titles/Q5/review", json={"stars": 6}).status_code == 422
    assert browser.put("/titles/Q999/review", json={"stars": 3}).status_code == 404


def test_home_leads_with_a_pick_and_offers_rows(browser: TestClient) -> None:
    """FR-72, FR-74."""
    browser.post("/account", json={"name": "Rita"})
    cold = browser.get("/home").json()
    browser.put("/titles/Q5/review", json={"stars": 5})
    warm = browser.get("/home").json()

    assert not cold["personal"] and cold["pick"]["name"] == "Orbit"
    assert [r["title"] for r in cold["rows"]] == ["Popular movies", "Popular series"]
    assert warm["pick"]["reason"] == "Because you gave Orbit 5 stars"
    assert browser.get("/titles/Q5/similar").json()[0]["name"] == "Orbit Returns"


def test_a_list_in_the_chat_comes_with_cards(browser: TestClient) -> None:
    """FR-73: and the cards of one turn do not stay for the next."""
    browser.post("/account", json={"name": "Rita"})
    browser.put("/titles/Q5/watchlist")

    listed = browser.post("/chat/messages", json={"text": "My watchlist"}).json()
    after = browser.post("/chat/messages", json={"text": "What you know about me"}).json()

    assert [c["name"] for c in listed["cards"]] == ["Orbit"]
    assert listed["cards"][0]["poster"] is None
    assert after["cards"] == []
