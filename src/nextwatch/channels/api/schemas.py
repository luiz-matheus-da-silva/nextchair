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


class NewReview(_Input):
    stars: int = Field(ge=1, le=5)
    text: str = Field(default="", max_length=1000)


class ReviewOut(BaseModel):
    stars: int
    text: str
    praised: list[str]
    criticised: list[str]


class TitleSummary(BaseModel):
    id: str
    name: str
    year: int
    kind: str
    genres: list[str]
    stars: int | None
    verdict: str | None
    in_watchlist: bool


class TitleDetail(TitleSummary):
    description: str
    directors: list[str]
    cast: list[str]
    review: ReviewOut | None


class TitlePage(BaseModel):
    items: list[TitleSummary]
    next_cursor: str | None
    total: int


class Facets(BaseModel):
    genres: list[str]
    decades: list[int]


class Suggested(TitleSummary):
    reason: str | None


class Recommendations(BaseModel):
    # False when nothing is known about the user and these are only popular titles.
    personal: bool
    reviews: int
    items: list[Suggested]
