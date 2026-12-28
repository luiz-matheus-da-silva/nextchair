"""What the model extracts from one message. It names things; code checks them."""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Intent(StrEnum):
    RECOMMEND = "recommend"
    MORE = "more"
    RATE = "rate"
    WATCHLIST = "watchlist"
    TITLE_INFO = "title_info"
    TASTE_SHOW = "taste_show"
    TASTE_CHANGE = "taste_change"
    ERASE = "erase"
    GREETING = "greeting"
    OFF_TOPIC = "off_topic"
    UNCLEAR = "unclear"


class Understanding(BaseModel):
    model_config = ConfigDict(extra="ignore")

    intent: Intent
    language: Literal["en", "es", "pt"] | None = None
    kind: Literal["movie", "series"] | None = None
    genres: list[str] = Field(default_factory=list)
    not_genres: list[str] = Field(default_factory=list)
    year_from: int | None = Field(default=None, ge=1880, le=2100)
    year_to: int | None = Field(default=None, ge=1880, le=2100)
    people: list[str] = Field(default_factory=list)
    # Of the film itself, as in "a Japanese movie", not the language being spoken (FR-93).
    original_language: str | None = Field(default=None, pattern="^[a-z]{2}$")
    # Streaming services named, and subjects such as "zombies" in English.
    services: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    title: str | None = None
    # The number of an item in the list the assistant showed.
    reference: int | None = Field(default=None, ge=1, le=10)
    verdict: Literal["liked", "disliked", "seen"] | None = None
    # A score the user gave, and what they wrote about the title (FR-33).
    stars: int | None = Field(default=None, ge=1, le=5)
    review: str | None = Field(default=None, max_length=1000)
    watchlist: Literal["add", "show", "remove"] | None = None
    mood: str | None = Field(default=None, max_length=200)
    # True for a taste that holds beyond today (FR-42).
    lasting: bool = False
    forget: bool = False
    note: str | None = Field(default=None, max_length=200)
