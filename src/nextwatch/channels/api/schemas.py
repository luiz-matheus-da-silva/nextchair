"""What the API accepts and returns."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from nextwatch.domain.value_objects.language import Language


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class NewAccount(_Input):
    name: str = Field(min_length=1, max_length=80)
    language: Language = Language.EN


class LanguageChoice(_Input):
    language: Language


class ExistingAccount(_Input):
    id: UUID


class Message(_Input):
    # Bounded, because every message may cost a model call.
    text: str = Field(min_length=1, max_length=500)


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
    poster: str | None
    backdrop: str | None = None
    # TMDB's audience score out of 10.
    score: float | None = None
    votes: int = 0


class PublicReviewOut(BaseModel):
    author: str
    text: str
    score: float | None
    written: str
    url: str


class OfferOut(BaseModel):
    service: str
    way: str
    logo: str | None


class TitleDetail(TitleSummary):
    description: str
    synopsis: str | None = None
    # The article it was taken from.
    synopsis_url: str | None = None
    directors: list[str]
    cast: list[str]
    # A photo's address, by the person's name.
    photos: dict[str, str] = Field(default_factory=dict)
    public_reviews: list[PublicReviewOut] = Field(default_factory=list)
    offers: list[OfferOut] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    review: ReviewOut | None


class ReviewedTitle(BaseModel):
    title: TitleSummary
    stars: int
    text: str
    written_at: datetime | None


class ReviewPage(BaseModel):
    items: list[ReviewedTitle]
    next_cursor: str | None
    total: int


class TitlePage(BaseModel):
    items: list[TitleSummary]
    next_cursor: str | None
    total: int


class ServiceOut(BaseModel):
    key: str
    name: str


class Translation(BaseModel):
    text: str


class Facets(BaseModel):
    genres: list[str]
    decades: list[int]
    services: list[ServiceOut]
    languages: list[str]
    # True when posters are shown, so that their source is credited (FR-71).
    posters: bool


class Suggested(TitleSummary):
    synopsis: str | None = None
    reason: str | None


class Recommendations(BaseModel):
    # False when nothing is known about the user and these are only popular titles.
    personal: bool
    reviews: int
    items: list[Suggested]


class Card(TitleSummary):
    reason: str


class Answer(BaseModel):
    reply: str
    options: list[str]
    cards: list[Card]
    # No model could answer this one.
    unavailable: bool = False


class Account(BaseModel):
    id: UUID
    name: str
    language: Language
    # The last thing said, or the welcome, to show on arrival.
    last: Answer


class Row(BaseModel):
    title: str
    items: list[TitleSummary]


class Home(BaseModel):
    personal: bool
    reviews: int
    # The one title the page leads with.
    pick: Suggested | None
    rows: list[Row]
