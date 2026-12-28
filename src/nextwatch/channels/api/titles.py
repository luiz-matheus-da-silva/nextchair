"""Catalogue, reviews, watchlist, home and "for you" (FR-33, FR-60 to FR-74)."""

from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from threading import Lock
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from nextwatch.agent.reviews import Reviews
from nextwatch.agent.texts import reason as wording
from nextwatch.agent.texts import text
from nextwatch.channels.api.limit import RateLimit
from nextwatch.channels.api.schemas import (
    Facets,
    Home,
    NewReview,
    OfferOut,
    PublicReviewOut,
    Recommendations,
    ReviewedTitle,
    ReviewOut,
    ReviewPage,
    Row,
    ServiceOut,
    Suggested,
    TitleDetail,
    TitlePage,
    TitleSummary,
    Translation,
)
from nextwatch.domain.entities.title import Kind, Role, Title
from nextwatch.domain.rules.because import Because
from nextwatch.domain.rules.browse import Filters, Sort
from nextwatch.domain.rules.for_you import Reason, Suggestion
from nextwatch.domain.rules.names import plain
from nextwatch.domain.value_objects.ids import TitleId, UserId
from nextwatch.domain.value_objects.language import Language
from nextwatch.services.ports.translator import TranslationFailed, TranslationQuota
from nextwatch.services.use_cases.catalogue_pages import CataloguePages
from nextwatch.services.use_cases.library import Library
from nextwatch.services.use_cases.memory import Memory
from nextwatch.services.use_cases.translation import ReviewTranslations

# The image size that suits a card on a sharp screen.
ROW_SIZE = 12
MAX_KEYWORDS = 12


@dataclass(frozen=True, slots=True, kw_only=True)
class Mine:
    """What this user has said about titles, read once per request."""

    stars: dict[str, int]
    verdicts: dict[str, str]
    watching: tuple[str, ...]
    language: Language

    @classmethod
    def of(cls, memory: Memory, user_id: UserId) -> "Mine":
        return cls(
            stars={i: r.stars for i, r in memory.reviews(user_id).items()},
            verdicts={i: v.value for i, v in memory.ratings(user_id).items()},
            watching=memory.watchlist(user_id),
            language=memory.language(user_id),
        )

    def summary(self, title: Title) -> TitleSummary:
        return TitleSummary(
            id=title.id,
            name=title.name_in(self.language),
            year=title.year,
            kind=title.kind.value,
            genres=sorted(title.genres),
            stars=self.stars.get(title.id),
            verdict=self.verdicts.get(title.id),
            in_watchlist=title.id in self.watching,
            poster=title.poster or None,
            backdrop=title.backdrop,
            score=title.score,
            votes=title.votes,
        )


def _suggested(own: Mine, suggestion: Suggestion) -> Suggested:
    why = suggestion.reason
    summary = suggestion.title.synopsis_in(own.language)
    return Suggested(
        **own.summary(suggestion.title).model_dump(),
        reason=wording(why, own.language) if why else None,
        synopsis=summary.text if summary else None,
    )


def _rows(
    library: Library,
    own: Mine,
    suggestions: Sequence[Suggestion],
    personal: bool,
    because: Sequence[Because],
) -> list[Row]:
    rows: list[tuple[str, list[Title]]] = []
    if personal:
        rows.append((text("row_picked", own.language), [s.title for s in suggestions[:ROW_SIZE]]))
        for row in because:
            why = Reason("rated", title=row.title, stars=row.stars)
            rows.append((wording(why, own.language), list(row.similar)))
    listed = [t for i in own.watching if (t := library.get(TitleId(i)))]
    rows.append((text("row_watchlist", own.language), listed))
    popular = sorted(library.titles(), key=lambda t: (-t.popularity, t.name))
    for key, kind in (("row_movies", Kind.MOVIE), ("row_series", Kind.SERIES)):
        unseen = [t for t in popular if t.kind is kind and t.id not in own.verdicts]
        rows.append((text(key, own.language), unseen[:ROW_SIZE]))
    return [Row(title=h, items=[own.summary(t) for t in titles]) for h, titles in rows if titles]


def title_routes(
    library: Library,
    memory: Memory,
    reviews: Reviews,
    member: Callable[..., UserId],
    turns: "dict[UserId, Lock]",
    limit: RateLimit,
    translations: ReviewTranslations,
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
        own = mine(user_id)
        review = memory.reviews(user_id).get(title.id)
        return TitleDetail(
            **own.summary(title).model_dump(),
            description=title.description_in(own.language),
            synopsis=summary.text if (summary := title.synopsis_in(own.language)) else None,
            synopsis_url=summary.url if summary else None,
            directors=[c.name for c in title.credits if c.role is Role.DIRECTOR],
            cast=[c.name for c in title.credits if c.role is Role.ACTOR],
            photos={c.name: c.photo for c in title.credits if c.photo},
            offers=[OfferOut(**asdict(o)) for o in title.offers],
            keywords=sorted(title.keywords)[:MAX_KEYWORDS],
            public_reviews=[PublicReviewOut(**asdict(r)) for r in library.public_reviews(title.id)],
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
        service: Annotated[str | None, Query(max_length=40)] = None,
        language: Annotated[str | None, Query(pattern="^[a-z]{2}$")] = None,
        min_score: Annotated[int | None, Query(ge=1, le=9)] = None,
        sort: Sort = Sort.POPULAR,
        cursor: Annotated[str | None, Query(max_length=20)] = None,
        limit: Annotated[int, Query(ge=1, le=48)] = 24,
    ) -> TitlePage:
        filters = Filters(
            query=plain(q),
            kind=kind,
            genre=genre,
            decade=decade,
            service=service,
            language=language,
            min_score=min_score,
            sort=sort,
        )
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
            decades=list(pages.decades),
            services=[ServiceOut(key=k, name=n) for k, n in pages.services],
            languages=list(pages.languages),
            posters=any(t.poster for t in library.titles()),
        )

    @router.get("/titles/{title_id}")
    def one(title_id: str, user_id: Member) -> TitleDetail:
        return detail(user_id, found(title_id))

    @router.get("/titles/{title_id}/reviews/{index}/translation")
    def translated(title_id: str, index: int, language: Language, user_id: Member) -> Translation:
        # The text is read here, never taken from the request: this is no translator for
        # whatever someone sends.
        reviews = library.public_reviews(found(title_id).id)
        if not 0 <= index < len(reviews):
            raise HTTPException(404, "There is no such review.")
        limit.spend(str(user_id))
        try:
            return Translation(text=translations.translate(reviews[index].text, language))
        # Below 500 on purpose: the app is working, something it depends on is not.
        except TranslationQuota:
            raise HTTPException(429, "Today's translations are used up.") from None
        except TranslationFailed:
            raise HTTPException(424, "The translator did not answer.") from None

    @router.get("/reviews")
    def reviewed(
        user_id: Member,
        cursor: Annotated[str | None, Query(max_length=80)] = None,
        limit: Annotated[int, Query(ge=1, le=48)] = 20,
    ) -> ReviewPage:
        page, following, total = memory.review_page(user_id, cursor, limit)
        own = mine(user_id)
        return ReviewPage(
            items=[
                ReviewedTitle(
                    title=own.summary(title),
                    stars=r.stars,
                    text=r.text,
                    written_at=r.written_at,
                )
                for r in page
                if (title := library.get(r.title_id))
            ],
            next_cursor=following,
            total=total,
        )

    @router.put("/titles/{title_id}/review")
    def save_review(title_id: str, new: NewReview, user_id: Member) -> TitleDetail:
        title = found(title_id)
        limit.spend(str(user_id))
        with turns[user_id]:
            reviews.save(user_id, title.id, new.stars, new.text, memory.language(user_id))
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

    @router.get("/watchlist")
    def watchlisted(user_id: Member) -> list[TitleSummary]:
        own = mine(user_id)
        # The last one saved is the one most likely being looked for (FR-77).
        saved = (library.get(TitleId(i)) for i in reversed(own.watching))
        return [own.summary(t) for t in saved if t]

    @router.get("/recommendations")
    def recommendations(user_id: Member) -> Recommendations:
        result = pages.for_you(user_id)
        own = mine(user_id)
        return Recommendations(
            personal=result.personal,
            reviews=len(own.stars),
            items=[_suggested(own, s) for s in result.suggestions],
        )

    @router.get("/titles/{title_id}/similar")
    def similar(title_id: str, user_id: Member) -> list[TitleSummary]:
        title = found(title_id)
        own = mine(user_id)
        closest = library.similarity().closest(title, ROW_SIZE, [TitleId(i) for i in own.verdicts])
        return [own.summary(t) for t in closest]

    @router.get("/home")
    def home(user_id: Member) -> Home:
        result = pages.for_you(user_id)
        own = mine(user_id)
        pick, *others = result.suggestions or (None,)
        return Home(
            personal=result.personal,
            reviews=len(own.stars),
            pick=_suggested(own, pick) if pick else None,
            rows=_rows(
                library, own, [s for s in others if s], result.personal, pages.because(user_id)
            ),
        )

    return router
