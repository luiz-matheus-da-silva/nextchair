"""How many wanted titles reach the model: uv run python evals/search.py <provider:model>

Each request is read once by the model, as in the app, and what it said is kept in
search_wishes.json. Later runs rank the same wishes, so that only the ranking can change the result.

    --embedding NAME   rank with that model's vectors (run `nextwatch embed` for it first)
    --sweep            try several weights, comparing the sentence and the extracted subjects
    --holdout          use the requests kept aside, only to check a choice already made
"""

import argparse
import json
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

from langchain_core.messages import HumanMessage
from search_cases import CASES
from search_holdout import CASES as HOLDOUT
from sqlalchemy import create_engine

from nextwatch.agent.llm.client import FallbackModelClient
from nextwatch.agent.llm.factory import build_structured_model
from nextwatch.agent.nodes.context import App
from nextwatch.agent.nodes.understand import Understand
from nextwatch.bootstrap import embedder
from nextwatch.config import Settings
from nextwatch.data.unit_of_work import SqlUnitOfWork
from nextwatch.domain.entities.taste import Taste
from nextwatch.domain.entities.title import Kind
from nextwatch.domain.rules.meaning import words_to_compare
from nextwatch.domain.rules.ranking import MAX_CANDIDATES, MEANING, rank
from nextwatch.domain.value_objects.wishes import Wishes
from nextwatch.services.use_cases.library import Library
from nextwatch.services.use_cases.meaning import Meaning

CACHE = Path(__file__).with_name("search_wishes.json")
# Free tiers refuse calls that come too close together.
PAUSE_SECONDS = 7
WEIGHTS = (2.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0)
Cases = list[tuple[str, list[str]]]


def read_requests(library: Library, spec: str, cases: Cases) -> dict[str, Any]:
    cache: dict[str, Any] = json.loads(CACHE.read_text("utf-8")) if CACHE.exists() else {}
    missing = [text for text, _ in cases if text not in cache]
    if not missing:
        return cache
    settings = Settings()
    model = FallbackModelClient(
        [build_structured_model(spec, settings)], deadline=settings.model_timeout_seconds
    )
    # Reading a first message needs the catalogue and the model, never a user's memory.
    understand = Understand(App(library=library, memory=None, model=model))  # type: ignore[arg-type]
    for text in missing:
        request = understand({"messages": [HumanMessage(text)]})["request"]
        said = {k: v for k, v in asdict(request.wishes).items() if v}
        cache[text] = {"intent": request.intent, "wishes": said}
        CACHE.write_text(
            json.dumps(cache, ensure_ascii=False, indent=2, default=sorted) + "\n", "utf-8"
        )
        print("read:", text, flush=True)
        time.sleep(PAUSE_SECONDS)
    return cache


def wishes_from(said: dict[str, Any]) -> Wishes:
    kind = said.pop("kind", None)
    return Wishes(kind=Kind(kind) if kind else None, **said)


def measure(
    library: Library,
    cases: Cases,
    requests: dict[str, Any],
    closeness: dict[str, Any],
    weight: float,
    show: bool = False,
) -> tuple[float, int]:
    """Mean recall at 20, and how many requests got at least one wanted title."""
    titles = library.titles()
    recalls: list[float] = []
    hits = 0
    for text, wanted in cases:
        # Names not in the catalogue cannot be found by any ranking.
        relevant = {found[0].id: found[0].name for name in wanted if (found := library.find(name))}
        wishes = wishes_from(dict(requests[text]["wishes"]))
        ranked = rank(
            titles,
            wishes,
            Taste(),
            closeness=closeness.get(text),
            meaning_weight=weight,
        )
        reached = [relevant[t.id] for t in ranked.titles if t.id in relevant]
        recalls.append(len(reached) / min(len(relevant), MAX_CANDIDATES))
        hits += bool(reached)
        if show:
            print(f"{len(reached)}/{len(relevant)}  {text}  {reached}")
    return sum(recalls) / len(recalls), hits


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("reader", help="provider:model that reads the requests")
    parser.add_argument("--embedding")
    parser.add_argument("--weight", type=float, default=MEANING)
    parser.add_argument("--text", choices=("subjects", "app"), default="app")
    parser.add_argument("--sweep", action="store_true")
    parser.add_argument("--holdout", action="store_true")
    arguments = parser.parse_args()

    settings = Settings()
    engine = create_engine(settings.database_url.get_secret_value())

    def unit_of_work() -> SqlUnitOfWork:
        return SqlUnitOfWork(engine)

    library = Library(unit_of_work)
    cases = HOLDOUT if arguments.holdout else CASES
    requests = read_requests(library, arguments.reader, cases)

    def compare(kind: str) -> tuple[dict[str, Any], float]:
        """Every title's similarity to each request, and the mean seconds it took."""
        if not arguments.embedding:
            return {}, 0.0
        settings.embedding_model = arguments.embedding
        meaning = Meaning(unit_of_work, embedder(settings))
        meaning.closeness("warm up")
        started = time.perf_counter()
        found = {}
        for text, _ in cases:
            said = wishes_from(dict(requests[text]["wishes"]))
            if kind == "app":
                asked = words_to_compare(text, said.topics, said.mood) or ""
            else:
                asked = ", ".join([*sorted(said.topics), said.mood or ""]).strip(", ")
            found[text] = meaning.closeness(asked)
        return found, (time.perf_counter() - started) / len(cases)

    if arguments.sweep:
        for kind in ("subjects", "app"):
            closeness, seconds = compare(kind)
            for weight in WEIGHTS:
                recall, hits = measure(library, cases, requests, closeness, weight)
                print(
                    f"{arguments.embedding} {kind:8} weight {weight:4}: "
                    f"{recall:.1%}  {hits}/{len(cases)}  {seconds * 1000:.0f} ms"
                )
        return
    closeness, _ = compare(arguments.text)
    recall, hits = measure(library, cases, requests, closeness, arguments.weight, show=True)
    print(f"\nrecall@{MAX_CANDIDATES}: {recall:.1%}")
    print(f"requests with at least one: {hits}/{len(cases)}")


if __name__ == "__main__":
    main()
