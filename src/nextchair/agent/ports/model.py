"""The model as a port, so that tests never call a real one (constitution, rule 6)."""

from collections.abc import Sequence
from typing import Protocol, TypeVar

from langchain_core.messages import BaseMessage
from pydantic import BaseModel

Output = TypeVar("Output", bound=BaseModel)


class ModelClient(Protocol):
    def generate(self, messages: Sequence[BaseMessage], schema: type[Output]) -> Output:
        """Return a validated object, or raise ModelUnavailable."""
        ...
