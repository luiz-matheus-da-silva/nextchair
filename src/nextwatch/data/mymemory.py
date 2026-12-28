"""Translation by MyMemory's public API (FR-103).

No key and no address are sent, only the text. Without them the service allows about 5000
characters a day, so what was translated is kept and never asked again.
"""

import html
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Sequence
from typing import Any

from nextwatch.domain.value_objects.language import Language
from nextwatch.services.ports.translator import TranslationFailed, TranslationQuota

API = "https://api.mymemory.translated.net/get"
# The most bytes it takes in one request.
MAX_BYTES = 500
ATTEMPTS = 3
TARGETS = {Language.ES: "es", Language.PT: "pt-BR"}


def _get(url: str) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": "NextWatch"})
    with urllib.request.urlopen(request, timeout=15) as response:
        found: dict[str, Any] = json.load(response)
        return found


class MyMemory:
    def __init__(
        self,
        get: Callable[[str], dict[str, Any]] = _get,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._get = get
        self._sleep = sleep

    def translate(self, pieces: Sequence[str], language: Language) -> Sequence[str]:
        return tuple(self._one(piece, TARGETS[language]) for piece in pieces)

    def _one(self, piece: str, target: str) -> str:
        url = f"{API}?{urllib.parse.urlencode({'q': piece, 'langpair': f'en|{target}'})}"
        for attempt in range(ATTEMPTS):
            try:
                answer = self._get(url)
                status = int(answer.get("responseStatus") or 0)
                text = str((answer.get("responseData") or {}).get("translatedText") or "")
                # The service says the day's allowance is over in place of a translation.
                if status == 429 or text.startswith("MYMEMORY WARNING"):
                    raise TranslationQuota
                if status == 200 and text:
                    return html.unescape(text)
            except urllib.error.HTTPError as error:
                if error.code == 429:
                    raise TranslationQuota from None
                if error.code < 500:
                    raise TranslationFailed from None
            except (OSError, ValueError):
                pass
            if attempt < ATTEMPTS - 1:
                self._sleep(2**attempt)
        raise TranslationFailed
