"""FR-53: LangGraph Studio runs the graph without a channel, so without a session."""

from uuid import uuid4

import pytest
from langchain_core.messages import HumanMessage
from sqlalchemy import Engine

from nextwatch import bootstrap
from nextwatch.config import Settings
from nextwatch.domain.value_objects.ids import UserId


@pytest.mark.parametrize("context", [None, {}])
def test_the_graph_answers_without_a_session(
    engine: Engine,
    database_url: str,
    monkeypatch: pytest.MonkeyPatch,
    context: dict[str, str] | None,
) -> None:
    monkeypatch.setattr(bootstrap, "model_client", lambda settings: None)
    settings = Settings(database_url=database_url, model="ollama:unused")
    graph = bootstrap.studio_graph(settings, UserId(uuid4()))

    # A starter is read without the model, and reaches a node that needs the account.
    state = graph.invoke({"messages": [HumanMessage("What you know about me")]}, context=context)

    assert state["messages"][-1].type == "ai"
