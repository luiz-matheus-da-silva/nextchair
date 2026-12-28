"""The Movie Database, used for posters only (FR-70, FR-71)."""

import json
import urllib.error
import urllib.parse
import urllib.request

from pydantic import SecretStr

from nextwatch.domain.entities.title import Kind

API = "https://api.themoviedb.org/3"
PATHS = {Kind.MOVIE: "movie", Kind.SERIES: "tv"}


class TmdbPosters:
    def __init__(self, key: SecretStr) -> None:
        self._key = key

    def poster_path(self, kind: Kind, tmdb_id: int) -> str | None:
        key = self._key.get_secret_value()
        url = f"{API}/{PATHS[kind]}/{tmdb_id}"
        headers = {"Accept": "application/json"}
        # TMDB gives two credentials: a long read token for a header, or a short key for the URL.
        if len(key) > 40:
            headers["Authorization"] = f"Bearer {key}"
        else:
            url += "?" + urllib.parse.urlencode({"api_key": key})
        try:
            request = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(request, timeout=20) as response:
                path = json.load(response).get("poster_path")
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            # Never the URL: it may carry the key.
            raise RuntimeError(f"TMDB answered {error.code}") from None
        return str(path) if path else None
