"""Builds seed/catalogue.json from Wikidata (CC0). Run by hand when the catalogue should change."""

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ENDPOINT = "https://query.wikidata.org/sparql"
AGENT = "NextWatch-seed/0.1 (educational project)"
# Our vocabulary, and the words that put a Wikidata genre in it.
GENRES = {
    "action": ("action", "martial arts", "superhero"),
    "adventure": ("adventure",),
    "animation": ("animated", "animation", "anime"),
    "biography": ("biograph",),
    "comedy": ("comedy", "comedic", "sitcom", "parody", "satir"),
    "crime": ("crime", "gangster", "heist", "police"),
    "documentary": ("documentary",),
    "drama": ("drama",),
    "family": ("family", "children"),
    "fantasy": ("fantasy",),
    "history": ("histor", "period"),
    "horror": ("horror", "slasher", "zombie"),
    "musical": ("musical",),
    "mystery": ("mystery", "detective"),
    "romance": ("romance", "romantic"),
    "science fiction": ("science fiction", "dystopian", "cyberpunk"),
    "sport": ("sport", "boxing"),
    "thriller": ("thriller", "suspense"),
    "war": ("war film", "war drama", "war television", "anti-war"),
    "western": ("western",),
}
# Wikidata files animated works and miniseries under their own classes. For each kind: the classes,
# how well known a title must be to be included, and the property naming who made it.
KINDS = {
    "movie": (("Q11424", "Q202866", "Q29168811"), 45, "P57"),
    "series": (("Q5398426", "Q581714", "Q63952888", "Q1259759"), 25, "P170"),
}
ANIMATED = {"Q202866", "Q29168811", "Q581714", "Q63952888"}


# The IDs fanart.tv looks images up by (FR-70): TMDB's for films, TheTVDB's for series.
IMAGE_IDS = {"movie": ("tmdb", "P4947"), "series": ("tvdb", "P4835")}


# The other languages the application speaks (FR-84). Wikidata's Brazilian label is preferred.
LANGUAGES = {"es": ("es",), "pt": ("pt-br", "pt")}


def query(text: str) -> list[dict[str, str]]:
    body = urllib.parse.urlencode({"query": text}).encode()
    request = urllib.request.Request(
        ENDPOINT,
        data=body,
        headers={"User-Agent": AGENT, "Accept": "application/sparql-results+json"},
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                rows = json.load(response)["results"]["bindings"]
            return [{key: value["value"] for key, value in row.items()} for row in rows]
        # A response cut off half way is not valid JSON.
        except (OSError, ValueError) as error:
            print(f"retry after: {type(error).__name__}", file=sys.stderr)
            time.sleep(15 * (attempt + 1))
    raise RuntimeError("Wikidata did not answer")


def batches(items: list[str], size: int = 80) -> list[str]:
    return [
        " ".join(f"wd:{item}" for item in items[start : start + size])
        for start in range(0, len(items), size)
    ]


def name_of(entity: str) -> str:
    """The English name. A name spelled the same everywhere is filed under "mul" instead."""
    return (
        f' OPTIONAL {{ {entity} rdfs:label ?english. FILTER(LANG(?english)="en") }}'
        f' OPTIONAL {{ {entity} rdfs:label ?any. FILTER(LANG(?any)="mul") }}'
        " BIND(COALESCE(?english, ?any) AS ?name) FILTER(BOUND(?name))"
    )


def short(uri: str) -> str:
    return uri.rsplit("/", 1)[-1]


def genre_names(labels: set[str]) -> list[str]:
    return sorted(
        genre
        for genre, words in GENRES.items()
        if any(word in label for word in words for label in labels)
    )


def fetch(kind: str) -> list[dict[str, object]]:
    classes, minimum, maker = KINDS[kind]
    popularity: dict[str, int] = {}
    animated: set[str] = set()
    for wikidata_class in classes:
        for row in query(
            "SELECT ?item ?links WHERE {"
            f" ?item wdt:P31 wd:{wikidata_class}; wikibase:sitelinks ?links."
            f" FILTER(?links > {minimum}) }}"
        ):
            popularity[short(row["item"])] = int(row["links"])
            if wikidata_class in ANIMATED:
                animated.add(short(row["item"]))
    titles: dict[str, dict[str, object]] = {}
    for values in batches(sorted(popularity)):
        for row in query(
            "SELECT ?item ?name ?about (MIN(YEAR(?date)) AS ?year)"
            f" WHERE {{ VALUES ?item {{ {values} }}"
            f"{name_of('?item')}"
            ' OPTIONAL { ?item schema:description ?about. FILTER(LANG(?about)="en") }'
            " OPTIONAL { ?item wdt:P577|wdt:P580 ?date } } GROUP BY ?item ?name ?about"
        ):
            if "year" not in row:
                continue
            titles[short(row["item"])] = {
                "id": short(row["item"]),
                "kind": kind,
                "name": row["name"],
                "year": int(row["year"]),
                "description": row.get("about", ""),
                "popularity": popularity[short(row["item"])],
                "genres": set(),
                "people": [],
                "tmdb": None,
                "tvdb": None,
            }
        for row in query(
            f"SELECT ?item ?label WHERE {{ VALUES ?item {{ {values} }} ?item wdt:P136 ?genre."
            ' ?genre rdfs:label ?label. FILTER(LANG(?label)="en") }'
        ):
            if title := titles.get(short(row["item"])):
                title["genres"].add(row["label"].lower())  # type: ignore[attr-defined]
        field, prop = IMAGE_IDS[kind]
        for row in query(
            f"SELECT ?item ?ident WHERE {{ VALUES ?item {{ {values} }} ?item wdt:{prop} ?ident. }}"
        ):
            if (title := titles.get(short(row["item"]))) and row["ident"].isdigit():
                title[field] = int(row["ident"])
        for language, tags in LANGUAGES.items():
            for field, prop in (("name", "rdfs:label"), ("description", "schema:description")):
                wanted = " ".join(f'"{tag}"' for tag in tags)
                for row in query(
                    f"SELECT ?item ?text ?tag WHERE {{ VALUES ?item {{ {values} }}"
                    f" VALUES ?tag {{ {wanted} }} ?item {prop} ?text. FILTER(LANG(?text)=?tag) }}"
                ):
                    if title := titles.get(short(row["item"])):
                        key = f"{field}_{language}"
                        # The first tag listed wins, whatever order the rows arrive in.
                        if row["tag"] == tags[0] or key not in title:
                            title[key] = row["text"]
        for role, prop, limit in (("director", maker, 2), ("actor", "P161", 5)):
            for row in query(
                f"SELECT ?item ?person ?name WHERE {{ VALUES ?item {{ {values} }}"
                f" ?item wdt:{prop} ?person.{name_of('?person')} }}"
            ):
                title = titles.get(short(row["item"]))
                if title is None:
                    continue
                people: list[dict[str, str]] = title["people"]  # type: ignore[assignment]
                if sum(p["role"] == role for p in people) < limit:
                    people.append({"id": short(row["person"]), "name": row["name"], "role": role})
        print(f"{kind}: {len(titles)}", flush=True)
        time.sleep(1)
    for key, title in titles.items():
        title["genres"] = genre_names(title["genres"])  # type: ignore[arg-type]
        if key in animated:
            title["genres"] = sorted({*title["genres"], "animation"})  # type: ignore[misc]
    return [t for t in titles.values() if t["genres"]]


def main() -> None:
    titles = [title for kind in KINDS for title in fetch(kind)]
    titles.sort(key=lambda t: (-int(str(t["popularity"])), str(t["id"])))
    # Imported here: that module imports this one.
    from fetch_synopses import add_synopses

    add_synopses(titles)
    target = Path(__file__).parents[1] / "seed" / "catalogue.json"
    lines = ",\n".join(json.dumps(t, ensure_ascii=False) for t in titles)
    target.parent.mkdir(exist_ok=True)
    target.write_text(f"[\n{lines}\n]\n", encoding="utf-8")
    print(f"{len(titles)} titles written")


if __name__ == "__main__":
    main()
