"""The collaborators that several nodes need."""

from dataclasses import dataclass

from nextwatch.agent.ports.model import ModelClient
from nextwatch.agent.reviews import Reviews
from nextwatch.services.use_cases.library import Library
from nextwatch.services.use_cases.meaning import Meaning
from nextwatch.services.use_cases.memory import Memory


@dataclass(frozen=True, slots=True, kw_only=True)
class App:
    library: Library
    memory: Memory
    model: ModelClient
    meaning: Meaning | None = None

    @property
    def reviews(self) -> Reviews:
        return Reviews(self.memory, self.model)
