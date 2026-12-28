"""Retry, fallback and circuit breaking over several chat models (NFR-03)."""

import logging
import time
from collections.abc import Callable, Sequence
from functools import partial
from typing import Any, Protocol

from langchain_core.messages import BaseMessage
from langchain_core.runnables import Runnable

from nextchair.agent.errors import ModelUnavailable
from nextchair.agent.llm.circuit import CircuitBreaker
from nextchair.agent.llm.deadline import within
from nextchair.agent.ports.model import Output

ATTEMPTS_PER_MODEL = 2

logger = logging.getLogger(__name__)


class StructuredModel(Protocol):
    """The one method used from a LangChain chat model."""

    def with_structured_output(self, schema: Any, **kwargs: Any) -> Runnable[Any, Any]: ...


class FallbackModelClient:
    def __init__(
        self,
        models: Sequence[StructuredModel],
        *,
        now: Callable[[], float] = time.monotonic,
        deadline: float = 60,
    ) -> None:
        self._deadline = deadline
        # One breaker per model, kept for as long as the program runs.
        self._models = tuple((model, CircuitBreaker(now)) for model in models)

    def generate(self, messages: Sequence[BaseMessage], schema: type[Output]) -> Output:
        for position, (model, circuit) in enumerate(self._models):
            # The provider enforces the schema, which small local models need.
            structured = model.with_structured_output(schema)
            # The only retry layer: provider retries are off, so attempts do not multiply.
            for attempt in range(1, ATTEMPTS_PER_MODEL + 1):
                if not circuit.allows_call:
                    break
                try:
                    request = partial(structured.invoke, list(messages))
                    result = within(self._deadline, request)
                    # Any answer shows that the provider works, even an unusable one.
                    circuit.succeeded()
                    if isinstance(result, schema):
                        return result
                    failure = "InvalidOutput"
                except Exception as error:  # Providers share no common base exception.
                    failure = type(error).__name__
                    # Parsing errors are ValueErrors: the provider did answer.
                    if isinstance(error, ValueError):
                        circuit.succeeded()
                    else:
                        circuit.failed()
                # Only the type: error messages can quote what the customer wrote (NFR-02).
                logger.warning(
                    "model attempt failed: model=%d attempt=%d error=%s", position, attempt, failure
                )
        raise ModelUnavailable
