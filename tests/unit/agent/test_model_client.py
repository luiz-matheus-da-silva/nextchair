import threading
import time
from typing import Any

import pytest
from langchain_core.messages import HumanMessage
from langchain_core.runnables import Runnable, RunnableLambda
from pydantic import BaseModel

from nextwatch.agent.errors import ModelUnavailable
from nextwatch.agent.llm.client import FallbackModelClient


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


class Seconds:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


DOWN = ConnectionError()


def test_a_provider_that_is_down_is_skipped() -> None:
    primary, fallback = FakeModel(DOWN, DOWN), FakeModel(GOOD, GOOD, GOOD)
    client = FallbackModelClient([primary, fallback], now=Seconds())

    for _ in range(3):
        assert client.generate(MESSAGES, Answer) == GOOD

    assert primary.calls == 2  # Only the first message waited for it.


def test_it_is_tried_again_after_a_pause() -> None:
    clock = Seconds()
    primary, fallback = FakeModel(DOWN, DOWN, GOOD, GOOD), FakeModel(GOOD)
    client = FallbackModelClient([primary, fallback], now=clock)
    client.generate(MESSAGES, Answer)

    clock.now = 61
    client.generate(MESSAGES, Answer)
    client.generate(MESSAGES, Answer)

    assert (primary.calls, fallback.calls) == (4, 1)


def test_a_failed_trial_waits_again_after_one_call() -> None:
    clock = Seconds()
    primary, fallback = FakeModel(DOWN, DOWN, DOWN), FakeModel(GOOD, GOOD, GOOD)
    client = FallbackModelClient([primary, fallback], now=clock)
    client.generate(MESSAGES, Answer)

    clock.now = 61
    client.generate(MESSAGES, Answer)
    client.generate(MESSAGES, Answer)

    assert primary.calls == 3


def test_unusable_answers_do_not_open_the_circuit() -> None:
    """The provider is up: one odd message must not stop it for everyone."""
    primary = FakeModel(ValueError("bad json"), ValueError("bad json"), GOOD)
    client = FallbackModelClient([primary, FakeModel(GOOD)], now=Seconds())
    client.generate(MESSAGES, Answer)

    client.generate(MESSAGES, Answer)

    assert primary.calls == 3


def test_every_circuit_open_fails_at_once() -> None:
    only = FakeModel(DOWN, DOWN)
    client = FallbackModelClient([only], now=Seconds())
    for _ in range(2):
        with pytest.raises(ModelUnavailable):
            client.generate(MESSAGES, Answer)

    assert only.calls == 2


def test_a_call_that_never_returns_is_abandoned() -> None:
    """A library timeout does not always stop a slow answer."""
    release = threading.Event()

    class Hanging:
        def with_structured_output(self, schema: Any, **kwargs: Any) -> Runnable[Any, Any]:
            return RunnableLambda(lambda _: release.wait(30))

    client = FallbackModelClient([Hanging(), FakeModel(GOOD)], deadline=0.05)
    started = time.monotonic()

    assert client.generate(MESSAGES, Answer) == GOOD
    assert time.monotonic() - started < 5
    release.set()
