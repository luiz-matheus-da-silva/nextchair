"""What the API accepts and returns."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class NewAccount(_Input):
    name: str = Field(min_length=1, max_length=80)


class ExistingAccount(_Input):
    id: UUID


class Message(_Input):
    # Bounded, because every message costs a model call.
    text: str = Field(min_length=1, max_length=500)


class Account(BaseModel):
    id: UUID
    name: str | None
    # A question still waiting for an answer, to show on return.
    pending: str | None = None


class Reply(BaseModel):
    reply: str


class UpcomingAppointment(BaseModel):
    id: UUID
    service: str
    professional: str
    starts_at: datetime
