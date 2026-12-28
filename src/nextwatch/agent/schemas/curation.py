"""The model's choice among the candidates code retrieved."""

from pydantic import BaseModel, ConfigDict, Field


class Pick(BaseModel):
    model_config = ConfigDict(extra="ignore")

    number: int
    reason: str


class Curation(BaseModel):
    model_config = ConfigDict(extra="ignore")

    picks: list[Pick] = Field(default_factory=list)
