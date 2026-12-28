"""Reads the catalogue file, validating every title before any is saved (FR-52)."""

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from nextwatch.domain.entities.title import Credit, Kind, Role, Synopsis, Title
from nextwatch.domain.value_objects.ids import PersonId, TitleId
from nextwatch.domain.value_objects.language import Language


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _Person(_Strict):
    id: str = Field(pattern=r"^Q\d+$")
    name: str = Field(min_length=1)
    role: Role


class _Synopsis(_Strict):
    text: str = Field(min_length=1)
    url: str = Field(pattern=r"^https://[a-z]+\.wikipedia\.org/")


class _Title(_Strict):
    id: str = Field(pattern=r"^Q\d+$")
    kind: Kind
    name: str = Field(min_length=1)
    year: int = Field(ge=1880, le=2100)
    description: str
    popularity: int = Field(ge=0)
    genres: list[str] = Field(min_length=1)
    people: list[_Person]
    tmdb: int | None = None
    tvdb: int | None = None
    name_es: str | None = None
    name_pt: str | None = None
    description_es: str | None = None
    description_pt: str | None = None
    synopses: dict[Language, _Synopsis] = {}


def read_catalogue(path: Path) -> list[Title]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [
        Title(
            id=TitleId(item.id),
            kind=item.kind,
            name=item.name,
            year=item.year,
            description=item.description,
            popularity=item.popularity,
            genres=frozenset(item.genres),
            tmdb_id=item.tmdb,
            tvdb_id=item.tvdb,
            name_es=item.name_es,
            name_pt=item.name_pt,
            description_es=item.description_es,
            description_pt=item.description_pt,
            synopses=tuple(Synopsis(k, v.text, v.url) for k, v in item.synopses.items()),
            credits=tuple(Credit(PersonId(p.id), p.name, p.role) for p in item.people),
        )
        for item in map(_Title.model_validate, raw)
    ]
