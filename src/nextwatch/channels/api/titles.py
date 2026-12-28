"""Catalogue, reviews, watchlist, home and "for you" (FR-33, FR-60 to FR-74)."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from threading import Lock
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from nextwatch.agent.reviews import Reviews
from nextwatch.channels.api.schemas import (
    Facets,
    Home,
    NewReview,
    Recommendations,
    ReviewOut,
    Row,
    Suggested,
    TitleDetail,
    TitlePage,
    TitleSummary,
)
from nextwatch.domain.entities.taste import Taste
from nextwatch.domain.entities.title import Kind, Role, Title
from nextwatch.domain.rules.browse import Filters
from nextwatch.domain.rules.for_you import Suggestion
from nextwatch.domain.rules.ranking import rank
from nextwatch.domain.value_objects.ids import TitleId, UserId
from nextwatch.domain.value_objects.wishes import Wishes
from nextwatch.services.use_cases.catalogue_pages import CataloguePages
from nextwatch.services.use_cases.library import Library, plain
from nextwatch.services.use_cases.memory import Memory

# The image size that suits a card on a sharp screen.
POSTERS = "https://image.tmdb.org/t/p/w342"
ROW_SIZE = 12
# A reason needs this many titles to earn a row of its own.
ROW_MINIMUM = 4


@dataclass(frozen=True, slots=True, kw_only=True)
class Mine:
    """What this user has said about titles, read once per request."""

    stars: dict[str, int]
    verdicts: dict[str, str]
    watching: tuple[str, ...]

    @classmethod
    def of(cls, memory: Memory, user_id: UserId) -> "Mine":
        return cls(
            stars={i: r.stars for i, r in memory.reviews(user_id).items()},
            verdicts={i: v.value for i, v in memory.ratings(user_id).items()},
            watching=memory.watchlist(user_id),
        )

    def summary(self, title: Title) -> TitleSummary:
        return TitleSummary(
            id=title.id,
            name=title.name,
            year=title.year,
            kind=title.kind.value,
            genres=sorted(title.genres),
            stars=self.stars.get(title.id),
            verdict=self.verdicts.get(title.id),
            in_watchlist=title.id in self.watching,
            poster=POSTERS + title.poster if title.poster else None,
        )


def _rows(
    library: Library, own: Mine, suggestions: Sequence[Suggestion], personal: bool
) -> list[Row]:
    rows: list[tuple[str, list[Title]]] = []
    if personal:
        rows.append(("Picked for you", [s.title for s in suggestions[:ROW_SIZE]]))
        reasons: dict[str, list[Title]] = {}
        for s in suggestions:
            if s.reason:
                reasons.setdefault(s.reason, []).append(s.title)
        # With one reason for everything, its row would only repeat the first.
        if len(reasons) > 1:
            rows += [r for r in reasons.items() if len(r[1]) >= ROW_MINIMUM][:2]
    listed = [t for i in own.watching if (t := library.get(TitleId(i)))]
    rows.append(("Your watchlist", listed))
    popular = sorted(library.titles(), key=lambda t: (-t.popularity, t.name))
    for heading, kind in (("Popular movies", Kind.MOVIE), ("Popular series", Kind.SERIES)):
        unseen = [t for t in popular if t.kind is kind and t.id not in own.verdicts]
        rows.append((heading, unseen[:ROW_SIZE]))
    return [Row(title=h, items=[own.summary(t) for t in titles]) for h, titles in rows if titles]


def title_routes(
    library: Library,
    memory: Memory,
    reviews: Reviews,
    member: Callable[..., UserId],
    turns: "dict[UserId, Lock]",
) -> APIRouter:
    router = APIRouter()
    pages = CataloguePages(library, memory)
    Member = Annotated[UserId, Depends(member)]

    def mine(user_id: UserId) -> Mine:
        return Mine.of(memory, user_id)

    def found(title_id: str) -> Title:
        title = library.get(TitleId(title_id))
        if title is None:
            raise HTTPException(404, "There is no title with that ID.")
        return title

    def detail(user_id: UserId, title: Title) -> TitleDetail:
        review = memory.reviews(user_id).get(title.id)
        return TitleDetail(
            **mine(user_id).summary(title).model_dump(),
            description=title.description,
            directors=[c.name for c in title.credits if c.role is Role.DIRECTOR],
            cast=[c.name for c in title.credits if c.role is Role.ACTOR],
            review=ReviewOut(
                stars=review.stars,
                text=review.text,
                praised=list(review.praised),
                criticised=list(review.criticised),
            )
            if review
            else None,
        )

    @router.get("/titles")
    def search(
        user_id: Member,
        q: Annotated[str, Query(max_length=80)] = "",
        kind: Kind | None = None,
        genre: Annotated[str | None, Query(max_length=40)] = None,
        decade: Annotated[int | None, Query(ge=1880, le=2100)] = None,
        cursor: Annotated[str | None, Query(max_length=20)] = None,
        limit: Annotated[int, Query(ge=1, le=48)] = 24,
    ) -> TitlePage:
        filters = Filters(query=plain(q), kind=kind, genre=genre, decade=decade)
        page = pages.search(filters, cursor, limit)
        own = mine(user_id)
        return TitlePage(
            items=[own.summary(t) for t in page.titles],
            next_cursor=page.next_cursor,
            total=page.total,
        )

    # Declared before "/titles/{title_id}", which would otherwise take "facets" for an ID.
    @router.get("/titles/facets")
    def facets(user_id: Member) -> Facets:
        return Facets(
            genres=list(library.genres()),
            decades=list(pages.decades()),
            posters=any(t.poster for t in library.titles()),
        )

    @router.get("/titles/{title_id}")
    def one(title_id: str, user_id: Member) -> TitleDetail:
        return detail(user_id, found(title_id))

    @router.put("/titles/{title_id}/review")
    def save_review(title_id: str, new: NewReview, user_id: Member) -> TitleDetail:
        title = found(title_id)
        with turns[user_id]:
            reviews.save(user_id, title.id, new.stars, new.text)
        return detail(user_id, title)

    @router.delete("/titles/{title_id}/review", status_code=204)
    def delete_review(title_id: str, user_id: Member) -> None:
        memory.forget_title(user_id, found(title_id).id)

    @router.put("/titles/{title_id}/watchlist", status_code=204)
    def watch(title_id: str, user_id: Member) -> None:
        memory.watch(user_id, found(title_id).id)

    @router.delete("/titles/{title_id}/watchlist", status_code=204)
    def unwatch(title_id: str, user_id: Member) -> None:
        memory.unwatch(user_id, found(title_id).id)

    @router.get("/recommendations")
    def recommendations(user_id: Member) -> Recommendations:
        result = pages.for_you(user_id)
        own = mine(user_id)
        return Recommendations(
            personal=result.personal,
            reviews=len(own.stars),
            items=[
                Suggested(**own.summary(s.title).model_dump(), reason=s.reason)
                for s in result.suggestions
            ],
        )

    @router.get("/titles/{title_id}/similar")
    def similar(title_id: str, user_id: Member) -> list[TitleSummary]:
        title = found(title_id)
        own = mine(user_id)
        ranked = rank(
            library.titles(),
            Wishes(like_title=title.id),
            Taste(),
            [TitleId(i) for i in own.verdicts],
        )
        return [own.summary(t) for t in ranked.titles[:ROW_SIZE]]

    @router.get("/home")
    def home(user_id: Member) -> Home:
        result = pages.for_you(user_id)
        own = mine(user_id)
        pick, *others = result.suggestions or (None,)
        return Home(
            personal=result.personal,
            reviews=len(own.stars),
            pick=Suggested(**own.summary(pick.title).model_dump(), reason=pick.reason)
            if pick
            else None,
            rows=_rows(library, own, [s for s in others if s], result.personal),
        )

    return router
