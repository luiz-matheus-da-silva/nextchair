"""What the model reads in a review's text."""

from pydantic import BaseModel, ConfigDict, Field


class ReviewReading(BaseModel):
    model_config = ConfigDict(extra="ignore")

    praised: list[str] = Field(default_factory=list)
    criticised: list[str] = Field(default_factory=list)
