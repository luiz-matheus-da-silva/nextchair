"""What the API accepts and returns."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class NewAccount(_Input):
    name: str = Field(min_length=1, max_length=80)


class ExistingAccount(_Input):
    id: UUID


class Message(_Input):
    # Bounded, because every message may cost a model call.
    text: str = Field(min_length=1, max_length=500)


class Answer(BaseModel):
    reply: str
    options: list[str]


class Account(BaseModel):
    id: UUID
    name: str
    # The last thing said, or the welcome, to show on arrival.
    last: Answer


class WatchlistItem(BaseModel):
    id: str
    name: str
    year: int
    kind: str
