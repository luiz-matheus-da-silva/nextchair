"""Retry and fallback over several chat models (NFR-03)."""

import logging
from collections.abc import Sequence
from typing import Any, Protocol

from langchain_core.messages import BaseMessage
from langchain_core.runnables import Runnable

from nextchair.agent.errors import ModelUnavailable
from nextchair.agent.ports.model import Output

ATTEMPTS_PER_MODEL = 2

logger = logging.getLogger(__name__)


class StructuredModel(Protocol):
    """The one method used from a LangChain chat model."""

    def with_structured_output(self, schema: Any, **kwargs: Any) -> Runnable[Any, Any]: ...


class FallbackModelClient:
    def __init__(self, models: Sequence[StructuredModel]) -> None:
        self._models = tuple(models)

    def generate(self, messages: Sequence[BaseMessage], schema: type[Output]) -> Output:
        for position, model in enumerate(self._models):
            # The provider enforces the schema, which small local models need.
            structured = model.with_structured_output(schema, method="json_schema")
            # The only retry layer: provider retries are off, so attempts do not multiply.
            for attempt in range(1, ATTEMPTS_PER_MODEL + 1):
                try:
                    result = structured.invoke(list(messages))
                    if isinstance(result, schema):
                        return result
                    failure = "InvalidOutput"
                except Exception as error:  # Providers share no common base exception.
                    failure = type(error).__name__
                # Only the type: error messages can quote what the customer wrote (NFR-02).
                logger.warning(
                    "model attempt failed: model=%d attempt=%d error=%s", position, attempt, failure
                )
        raise ModelUnavailable
