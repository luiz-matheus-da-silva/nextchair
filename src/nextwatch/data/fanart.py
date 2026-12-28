"""fanart.tv, the source of posters and wallpapers (FR-70, FR-71)."""

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Sequence
from typing import Any

from pydantic import SecretStr

from nextwatch.domain.entities.title import Kind, Title
from nextwatch.services.ports.artwork import Art

API = "https://webservice.fanart.tv/v3"
ATTEMPTS = 4
# Where each kind is looked up, and what its two images are called.
FIELDS = {
    Kind.MOVIE: ("movies", "movieposter", "moviebackground"),
    Kind.SERIES: ("tv", "tvposter", "showbackground"),
}


class FanartArt:
    def __init__(self, key: SecretStr) -> None:
        self._key = key

    def art(self, title: Title) -> Art:
        path, poster, backdrop = FIELDS[title.kind]
        ident = title.tmdb_id if title.kind is Kind.MOVIE else title.tvdb_id
        query = urllib.parse.urlencode({"api_key": self._key.get_secret_value()})
        request = urllib.request.Request(
            f"{API}/{path}/{ident}?{query}", headers={"Accept": "application/json"}
        )
        found = self._ask(request)
        if found is None:
            return Art()
        return Art(best(found.get(poster, ())), best(found.get(backdrop, ())))

    def _ask(self, request: urllib.request.Request) -> dict[str, Any] | None:
        """The answer, or None when the title is unknown. A passing failure is tried again."""
        for attempt in range(ATTEMPTS):
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    found: dict[str, Any] = json.load(response)
                    return found
            except urllib.error.HTTPError as error:
                if error.code == 404:
                    return None
                # A refused key will be refused again; the URL is never shown, as it has it.
                if error.code in (401, 403) or attempt == ATTEMPTS - 1:
                    raise RuntimeError(f"fanart.tv answered {error.code}") from None
            except (OSError, ValueError):
                if attempt == ATTEMPTS - 1:
                    raise RuntimeError("fanart.tv did not answer") from None
            time.sleep(5 * (attempt + 1))
        return None


def best(images: Sequence[dict[str, Any]]) -> str | None:
    """English or wordless art first, then whatever people liked most."""

    def rank(image: dict[str, Any]) -> tuple[bool, int]:
        likes = str(image.get("likes", "0"))
        return image.get("lang") in ("en", "00", ""), int(likes) if likes.isdigit() else 0

    usable = [i for i in images if str(i.get("url", "")).startswith("https://")]
    return str(max(usable, key=rank)["url"]) if usable else None
