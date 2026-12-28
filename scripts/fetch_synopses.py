"""Adds each title's opening summary from Wikipedia (CC BY-SA) to seed/catalogue.json (FR-79).

Run on its own to add them to the current catalogue; fetch_catalogue.py also calls it.
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path

from fetch_catalogue import AGENT, batches, query, short

LANGUAGES = ("pt", "en", "es")
# The most the API returns introductions for in one request.
PAGES = 20
# Enough for the premise without pushing the rest of the page away.
LIMIT = 900


def trimmed(text: str) -> str:
    """Whole paragraphs, then whole sentences, up to the limit."""
    kept = ""
    for paragraph in (p.strip() for p in text.split("\n") if p.strip()):
        joined = f"{kept}\n{paragraph}" if kept else paragraph
        if len(joined) > LIMIT:
            break
        kept = joined
    if kept:
        return kept
    head = text.strip()[:LIMIT]
    end = head.rfind(". ")
    return head[: end + 1] if end > 0 else head


def articles(ids: list[str], language: str) -> dict[str, str]:
    """The address of each title's article in one Wikipedia."""
    found: dict[str, str] = {}
    for values in batches(ids):
        for row in query(
            f"SELECT ?item ?article WHERE {{ VALUES ?item {{ {values} }}"
            f" ?article schema:about ?item; schema:isPartOf <https://{language}.wikipedia.org/>. }}"
        ):
            found[short(row["item"])] = row["article"]
    return found


def introductions(names: list[str], language: str) -> dict[str, str]:
    parameters = urllib.parse.urlencode(
        {
            "action": "query",
            "format": "json",
            "prop": "extracts",
            "exintro": 1,
            "explaintext": 1,
            "exlimit": PAGES,
            "redirects": 1,
            "titles": "|".join(names),
        }
    )
    request = urllib.request.Request(
        f"https://{language}.wikipedia.org/w/api.php",
        data=parameters.encode(),
        headers={"User-Agent": AGENT},
    )
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                result = json.load(response)["query"]
            break
        except urllib.error.HTTPError as error:
            # Too many requests: wait as long as the server asks.
            wait = int(error.headers.get("retry-after") or 10 * (attempt + 1))
            print(f"{language}: HTTP {error.code}, waiting {wait}s", flush=True)
            time.sleep(wait)
        except (OSError, ValueError, KeyError) as error:
            print(f"{language}: {type(error).__name__}, trying again", flush=True)
            time.sleep(10 * (attempt + 1))
    else:
        raise RuntimeError("Wikipedia did not answer")
    # The API may rename what was asked for; follow that back to our names.
    renamed = {
        change["from"]: change["to"]
        for key in ("normalized", "redirects")
        for change in result.get(key, [])
    }
    texts = {page["title"]: page.get("extract", "") for page in result["pages"].values()}
    found = {}
    for name in names:
        final = renamed.get(name, name)
        final = renamed.get(final, final)
        if text := texts.get(final):
            found[name] = trimmed(text)
    return found


def add_synopses(
    titles: list[dict[str, object]], save: Callable[[], None] = lambda: None
) -> None:
    """Fills in what is missing, so that running it again carries on where it stopped."""
    by_id = {str(t["id"]): t for t in titles}
    for language in LANGUAGES:
        wanted = [i for i, t in by_id.items() if language not in t.get("synopses", {})]  # type: ignore[operator]
        urls = articles(wanted, language)
        names = {
            i: urllib.parse.unquote(u.split("/wiki/", 1)[1]).replace("_", " ")
            for i, u in urls.items()
        }
        # The catalogue lists the best known first, and so is it filled.
        ids = [i for i in wanted if i in names]
        print(f"{language}: {len(ids)} articles to read", flush=True)
        for start in range(0, len(ids), PAGES):
            chunk = ids[start : start + PAGES]
            texts = introductions([names[i] for i in chunk], language)
            for ident in chunk:
                if text := texts.get(names[ident]):
                    synopses = by_id[ident].setdefault("synopses", {})
                    synopses[language] = {"text": text, "url": urls[ident]}  # type: ignore[index]
            if start % (PAGES * 10) == 0 or start + PAGES >= len(ids):
                save()
                print(f"{language}: {min(start + PAGES, len(ids))}/{len(ids)}", flush=True)
            time.sleep(1)


def main() -> None:
    target = Path(__file__).parents[1] / "seed" / "catalogue.json"
    titles = json.loads(target.read_text(encoding="utf-8"))

    def save() -> None:
        lines = ",\n".join(json.dumps(t, ensure_ascii=False) for t in titles)
        # Written aside first, so that a reader never sees half a file.
        partial = target.with_suffix(".tmp")
        partial.write_text(f"[\n{lines}\n]\n", encoding="utf-8")
        partial.replace(target)

    add_synopses(titles, save)


if __name__ == "__main__":
    main()
