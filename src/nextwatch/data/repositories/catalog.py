from collections import defaultdict
from collections.abc import Collection, Mapping, Sequence
from datetime import timedelta
from typing import Any

from sqlalchemy import Connection, delete, func, select, text, update
from sqlalchemy.dialects.postgresql import insert

from nextwatch.data.tables import (
    person,
    review_translation,
    title,
    title_embedding,
    title_genre,
    title_person,
    title_source,
)
from nextwatch.domain.entities.offer import Offer, Way
from nextwatch.domain.entities.public_review import PublicReview
from nextwatch.domain.entities.title import Credit, Kind, Role, Synopsis, Title
from nextwatch.domain.rules.clean import markup_only, visible
from nextwatch.domain.rules.names import plain
from nextwatch.domain.rules.services import service_key
from nextwatch.domain.value_objects.ids import PersonId, TitleId
from nextwatch.domain.value_objects.language import Language
from nextwatch.services.ports.artwork import Art
from nextwatch.services.ports.embedder import Vector

MAX_PUBLIC_TEXT = 2000
SOURCE_SITE = "https://www.themoviedb.org/"
LOGOS = "https://image.tmdb.org/t/p/w92"
# Where the user is: offers differ from one country to another.
REGION = "BR"
NOTHING: tuple[frozenset[str], tuple[Offer, ...]] = (frozenset(), ())
# What TMDB calls each way of watching.
WAYS = {
    "flatrate": Way.STREAM,
    "free": Way.STREAM,
    "ads": Way.STREAM,
    "rent": Way.RENT,
    "buy": Way.BUY,
}


class SqlCatalogRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def _source_facts(self) -> dict[str, tuple[frozenset[str], tuple[Offer, ...]]]:
        """Keywords and where to watch, picked out of what the source answered."""
        data = title_source.c.data
        query = select(
            title_source.c.title_id,
            # Films and series file their keywords under different names.
            func.coalesce(data["keywords"]["keywords"], data["keywords"]["results"]),
            data["watch/providers"]["results"][REGION],
        )
        return {
            row[0]: (
                frozenset(str(k["name"]).lower() for k in row[1] or []),
                _offers(row[2] or {}),
            )
            for row in self._connection.execute(query)
        }

    def load(self) -> Sequence[Title]:
        facts = self._source_facts()
        genres: defaultdict[str, set[str]] = defaultdict(set)
        for row in self._connection.execute(select(title_genre)):
            genres[row.title_id].add(row.genre)
        credits: defaultdict[str, list[Credit]] = defaultdict(list)
        joined = (
            select(title_person.c.title_id, title_person.c.role, person.c.id, person.c.name)
            .join(person, person.c.id == title_person.c.person_id)
            .order_by(title_person.c.position)
        )
        for credit in self._connection.execute(joined):
            credits[credit.title_id].append(
                Credit(PersonId(credit.id), credit.name, Role(credit.role))
            )
        # A person the source and Wikidata both know keeps one ID, which tastes point at.
        known: dict[str, str] = {}
        for p in self._connection.execute(select(person).order_by(person.c.id)):
            known.setdefault(plain(p.name), p.id)
        return tuple(
            Title(
                id=TitleId(row.id),
                kind=Kind(row.kind),
                name=row.name,
                year=row.year,
                description=row.description,
                popularity=row.popularity,
                genres=frozenset(genres[row.id]),
                credits=_credits(row.credits, known) or tuple(credits[row.id]),
                score=row.score,
                votes=row.votes,
                original_language=row.original_language,
                keywords=facts.get(row.id, NOTHING)[0],
                offers=facts.get(row.id, NOTHING)[1],
                tmdb_id=row.tmdb_id,
                poster=row.poster,
                backdrop=row.backdrop,
                tvdb_id=row.tvdb_id,
                name_es=row.name_es,
                name_pt=row.name_pt,
                description_es=row.description_es,
                description_pt=row.description_pt,
                synopses=tuple(
                    Synopsis(Language(code), value["text"], value["url"])
                    for code, value in row.synopses.items()
                ),
            )
            for row in self._connection.execute(select(title))
        )

    def save(self, titles: Sequence[Title]) -> None:
        if not titles:
            return
        statement = insert(title)
        self._connection.execute(
            statement.on_conflict_do_update(
                index_elements=[title.c.id],
                set_={
                    # A file without synopses keeps the ones already fetched.
                    "synopses": func.coalesce(
                        func.nullif(statement.excluded.synopses, text("'{}'::jsonb")),
                        title.c.synopses,
                    ),
                }
                | {
                    c: statement.excluded[c]
                    for c in (
                        "kind",
                        "name",
                        "year",
                        "description",
                        "popularity",
                        "tmdb_id",
                        "tvdb_id",
                        "name_es",
                        "name_pt",
                        "description_es",
                        "description_pt",
                    )
                },
            ),
            [
                {
                    "id": t.id,
                    "kind": t.kind.value,
                    "name": t.name,
                    "year": t.year,
                    "description": t.description,
                    "popularity": t.popularity,
                    "tmdb_id": t.tmdb_id,
                    "tvdb_id": t.tvdb_id,
                    "name_es": t.name_es,
                    "name_pt": t.name_pt,
                    "description_es": t.description_es,
                    "description_pt": t.description_pt,
                    "synopses": {
                        s.language.value: {"text": s.text, "url": s.url} for s in t.synopses
                    },
                }
                for t in titles
            ],
        )
        ids = [t.id for t in titles]
        self._connection.execute(delete(title_genre).where(title_genre.c.title_id.in_(ids)))
        self._connection.execute(delete(title_person).where(title_person.c.title_id.in_(ids)))
        if genres := [{"title_id": t.id, "genre": g} for t in titles for g in t.genres]:
            self._connection.execute(insert(title_genre), genres)
        people = {c.person_id: c.name for t in titles for c in t.credits}
        if people:
            self._connection.execute(
                insert(person).on_conflict_do_nothing(),
                [{"id": key, "name": name} for key, name in people.items()],
            )
        credits = {
            (t.id, c.person_id, c.role.value): position
            for t in titles
            for position, c in enumerate(t.credits)
        }
        if credits:
            self._connection.execute(
                insert(title_person),
                [
                    {"title_id": t, "person_id": p, "role": r, "position": n}
                    for (t, p, r), n in credits.items()
                ],
            )

    def public_reviews(self, title_id: TitleId, limit: int) -> Sequence[PublicReview]:
        query = select(title_source.c.data["reviews"]["results"]).where(
            title_source.c.title_id == title_id
        )
        found = self._connection.execute(query).scalar() or []
        # Third-party text: cleaned and bounded, and linked only to the source's own site.
        return tuple(
            PublicReview(
                author=visible(str(r.get("author") or ""))[:80],
                text=markup_only(visible(str(r.get("content") or ""))).strip()[:MAX_PUBLIC_TEXT],
                score=(r.get("author_details") or {}).get("rating"),
                written=str(r.get("created_at") or "")[:10],
                url=url if (url := str(r.get("url") or "")).startswith(SOURCE_SITE) else "",
            )
            for r in found[:limit]
        )

    def translation(self, text_hash: str, language: Language) -> str | None:
        query = select(review_translation.c.translated).where(
            review_translation.c.text_hash == text_hash,
            review_translation.c.language == language.value,
        )
        return self._connection.execute(query).scalar()

    def save_translation(self, text_hash: str, language: Language, translated: str) -> None:
        row = insert(review_translation).values(
            text_hash=text_hash, language=language.value, translated=translated
        )
        self._connection.execute(row.on_conflict_do_nothing())

    def embedded(self, model: str) -> Mapping[TitleId, str]:
        query = select(title_embedding.c.title_id, title_embedding.c.text_hash).where(
            title_embedding.c.model == model
        )
        return {TitleId(row[0]): row[1] for row in self._connection.execute(query)}

    def save_embeddings(self, model: str, embeddings: Mapping[TitleId, tuple[str, Vector]]) -> None:
        if not embeddings:
            return
        row = insert(title_embedding)
        self._connection.execute(
            row.on_conflict_do_update(
                index_elements=[title_embedding.c.title_id, title_embedding.c.model],
                set_={"text_hash": row.excluded.text_hash, "embedding": row.excluded.embedding},
            ),
            [
                {"title_id": i, "model": model, "text_hash": digest, "embedding": list(vector)}
                for i, (digest, vector) in embeddings.items()
            ],
        )

    def closeness(self, model: str, vector: Vector) -> Mapping[TitleId, float]:
        # Cosine similarity: 1 minus the distance pgvector computes.
        distance = title_embedding.c.embedding.cosine_distance(list(vector))
        query = select(title_embedding.c.title_id, 1 - distance).where(
            title_embedding.c.model == model
        )
        return {TitleId(row[0]): float(row[1]) for row in self._connection.execute(query)}

    def older_than(self, age: timedelta) -> Collection[TitleId]:
        # Compared on the database's clock, which is the one that stamped the rows.
        query = select(title_source.c.title_id).where(title_source.c.fetched_at < func.now() - age)
        return {TitleId(row[0]) for row in self._connection.execute(query)}

    def save_art(self, art: Mapping[TitleId, Art]) -> None:
        for title_id, images in art.items():
            if images.details is not None:
                row = insert(title_source).values(title_id=title_id, data=dict(images.details))
                self._connection.execute(
                    row.on_conflict_do_update(
                        index_elements=[title_source.c.title_id],
                        set_={"data": row.excluded.data, "fetched_at": func.now()},
                    )
                )
            # "" records that the question was asked and there was nothing.
            self._connection.execute(
                update(title)
                .where(title.c.id == title_id)
                .values(
                    poster=images.poster or "",
                    backdrop=images.backdrop,
                    score=images.score,
                    votes=images.votes,
                    original_language=images.original_language,
                    credits=[
                        {
                            "id": m.source_id,
                            "name": m.name,
                            "role": m.role.value,
                            "photo": m.photo,
                        }
                        for m in images.credits
                    ],
                )
            )
            if images.synopses:
                self._connection.execute(
                    update(title)
                    .where(title.c.id == title_id)
                    .values(
                        synopses={
                            s.language.value: {"text": s.text, "url": s.url}
                            for s in images.synopses
                        }
                    )
                )


def _credits(members: Sequence[Mapping[str, Any]], known: Mapping[str, str]) -> tuple[Credit, ...]:
    return tuple(
        Credit(
            PersonId(known.get(plain(m["name"])) or f"tmdb:{m['id']}"),
            m["name"],
            Role(m["role"]),
            m["photo"],
        )
        for m in members
    )


def _offers(region: Mapping[str, Any]) -> tuple[Offer, ...]:
    """One offer for each service and way, however many plans the service has."""
    offers: dict[tuple[str, Way], Offer] = {}
    for listed, way in WAYS.items():
        for p in sorted(region.get(listed, []), key=lambda p: p.get("display_priority", 0)):
            name, logo = str(p["provider_name"]), p.get("logo_path")
            offer = Offer(name, way, f"{LOGOS}{logo}" if logo else None)
            offers.setdefault((service_key(name), way), offer)
    return tuple(offers.values())
