from typing import Any

import pytest
from langchain_core.messages import HumanMessage
from langchain_core.runnables import Runnable, RunnableLambda
from pydantic import BaseModel

from nextchair.agent.errors import ModelUnavailable
from nextchair.agent.llm.client import FallbackModelClient


class Answer(BaseModel):
    text: str


class FakeModel:
    """Plays a script: each call returns the next item, or raises it."""

    def __init__(self, *script: object) -> None:
        self.script = list(script)
        self.calls = 0

    def with_structured_output(self, schema: Any, **kwargs: Any) -> Runnable[Any, Any]:
        def reply(_: object) -> object:
            self.calls += 1
            item = self.script.pop(0)
            if isinstance(item, Exception):
                raise item
            return item

        return RunnableLambda(reply)


MESSAGES = [HumanMessage("my name is Ana")]
GOOD = Answer(text="ok")


def test_primary_model_answers() -> None:
    primary, fallback = FakeModel(GOOD), FakeModel()

    result = FallbackModelClient([primary, fallback]).generate(MESSAGES, Answer)

    assert (result, primary.calls, fallback.calls) == (GOOD, 1, 0)


def test_timeout_is_retried_once() -> None:
    primary = FakeModel(TimeoutError(), GOOD)

    assert FallbackModelClient([primary]).generate(MESSAGES, Answer) == GOOD
    assert primary.calls == 2


@pytest.mark.parametrize("failure", [TimeoutError(), ValueError("bad json"), None])
def test_fallback_answers_when_primary_keeps_failing(failure: object) -> None:
    primary, fallback = FakeModel(failure, failure), FakeModel(GOOD)

    assert FallbackModelClient([primary, fallback]).generate(MESSAGES, Answer) == GOOD


def test_all_models_failing_gives_one_clear_error() -> None:
    """AC-09."""
    client = FallbackModelClient([FakeModel(TimeoutError(), TimeoutError())])

    with pytest.raises(ModelUnavailable) as error:
        client.generate(MESSAGES, Answer)

    assert "try again" in error.value.user_message


def test_logs_never_contain_message_content(caplog: pytest.LogCaptureFixture) -> None:
    """NFR-02."""
    leak = ValueError("invalid output: my name is Ana")
    client = FallbackModelClient([FakeModel(leak, leak)])

    with pytest.raises(ModelUnavailable):
        client.generate(MESSAGES, Answer)

    assert "ValueError" in caplog.text
    assert "Ana" not in caplog.text
