"""TMDB: posters, wallpapers, synopses and cast photos (FR-70, FR-71, FR-79, FR-91)."""

import json
import time
import urllib.error
import urllib.request
from collections.abc import Sequence
from typing import Any

from pydantic import SecretStr

from nextwatch.domain.entities.title import Kind, Role, Synopsis, Title
from nextwatch.domain.value_objects.language import Language
from nextwatch.services.ports.artwork import Art, Member

API = "https://api.themoviedb.org/3"
IMAGES = "https://image.tmdb.org/t/p/"
SITE = "https://www.themoviedb.org"
AGENT = "NextWatch/0.1 (educational project)"
ATTEMPTS = 4
EXTRAS = (
    "alternative_titles", "credits", "external_ids", "images", "keywords", "recommendations",
    "reviews", "similar", "translations", "videos", "watch/providers",
)  # fmt: skip
MOVIE_EXTRAS = ("release_dates",)
SERIES_EXTRAS = ("aggregate_credits", "content_ratings")
# The leading parts: enough to know a title by.
CAST = 10
# The regions preferred for a synopsis, best first.
REGIONS = {Language.ES: ("MX", "ES"), Language.PT: ("BR", "PT")}


class Tmdb:
    def __init__(self, token: SecretStr) -> None:
        self._token = token

    def art(self, title: Title) -> Art:
        kind, ident = ("movie", title.tmdb_id) if title.kind is Kind.MOVIE else ("tv", None)
        if kind == "tv":
            # Wikidata records TheTVDB's ID for series; TMDB knows which of its own that is.
            found = self._ask(f"/find/{title.tvdb_id}?external_source=tvdb_id") or {}
            ident = next((r["id"] for r in found.get("tv_results", [])), None)
        if ident is None:
            return Art()
        credits = "credits" if kind == "movie" else "aggregate_credits"
        # Everything TMDB offers about a title, in one request.
        extras = [*EXTRAS, *(MOVIE_EXTRAS if kind == "movie" else SERIES_EXTRAS)]
        data = self._ask(
            f"/{kind}/{ident}?language=en-US&include_image_language=en,es,pt,null"
            f"&append_to_response={','.join(extras)}"
        )
        if data is None:
            return Art()
        average, votes = score(data)
        return Art(
            poster=_image("w500", data.get("poster_path")),
            backdrop=_image("w1280", data.get("backdrop_path")),
            synopses=synopses(data, f"{SITE}/{kind}/{ident}"),
            credits=members(data.get(credits, {}), data.get("created_by", [])),
            score=average,
            votes=votes,
            original_language=data.get("original_language") or None,
            details=data,
        )

    def _ask(self, path: str) -> dict[str, Any] | None:
        """The answer, or None when unknown. A passing failure is tried again."""
        request = urllib.request.Request(
            API + path,
            headers={
                "Authorization": f"Bearer {self._token.get_secret_value()}",
                "User-Agent": AGENT,
            },
        )
        for attempt in range(ATTEMPTS):
            wait = 2.0 * (attempt + 1)
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    found: dict[str, Any] = json.load(response)
                    return found
            except urllib.error.HTTPError as error:
                if error.code == 404:
                    return None
                # A refused token will be refused again.
                if error.code in (401, 403) or attempt == ATTEMPTS - 1:
                    raise RuntimeError(f"TMDB answered {error.code}") from None
                wait = float(error.headers.get("retry-after") or wait)
            except (OSError, ValueError):
                if attempt == ATTEMPTS - 1:
                    raise RuntimeError("TMDB did not answer") from None
            time.sleep(wait)
        return None


def _image(size: str, path: str | None) -> str | None:
    return f"{IMAGES}{size}{path}" if path else None


def synopses(data: dict[str, Any], page: str) -> tuple[Synopsis, ...]:
    """The overview in each language that has one; readers fall back to English."""
    translated = data.get("translations", {}).get("translations", [])
    texts = {Language.EN: str(data.get("overview") or "")}
    for language, regions in REGIONS.items():
        by_region = {
            t.get("iso_3166_1"): t.get("data", {}).get("overview")
            for t in translated
            if t.get("iso_639_1") == language.value
        }
        texts[language] = next((by_region[r] for r in regions if by_region.get(r)), "")
    return tuple(Synopsis(code, text, page) for code, text in texts.items() if text)


def members(data: dict[str, Any], creators: Sequence[dict[str, Any]]) -> tuple[Member, ...]:
    """Who directed (who created, for a series), then the leading cast in billing order."""
    leads = data.get("cast", [])[:CAST]
    directors = [c for c in data.get("crew", []) if c.get("job") == "Director"]
    return tuple(
        Member(int(p["id"]), str(p["name"]), role, _image("w185", p.get("profile_path")))
        for role, people in ((Role.DIRECTOR, directors or creators), (Role.ACTOR, leads))
        for p in people
        if p.get("id") and p.get("name")
    )


def score(data: dict[str, Any]) -> tuple[float | None, int]:
    """No score until someone has voted."""
    votes = int(data.get("vote_count") or 0)
    return (round(float(data["vote_average"]), 1), votes) if votes else (None, 0)
