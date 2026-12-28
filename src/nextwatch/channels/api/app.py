"""Routes only: every rule lives behind the conversation and the use cases."""

from collections import defaultdict
from dataclasses import dataclass
from threading import Lock
from typing import Annotated, Protocol
from uuid import uuid4

from fastapi import Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.middleware.base import RequestResponseEndpoint

from nextwatch.agent.conversation import Reply
from nextwatch.agent.replies import starters
from nextwatch.agent.reviews import Reviews
from nextwatch.agent.texts import text as say
from nextwatch.channels.api.account import COOKIE, current_user, remember
from nextwatch.channels.api.limit import RateLimit
from nextwatch.channels.api.schemas import (
    Account,
    Answer,
    Card,
    ExistingAccount,
    LanguageChoice,
    Message,
    NewAccount,
    WatchlistItem,
)
from nextwatch.channels.api.titles import Mine, title_routes
from nextwatch.domain.value_objects.ids import TitleId, UserId
from nextwatch.domain.value_objects.language import Language
from nextwatch.services.use_cases.library import Library
from nextwatch.services.use_cases.memory import Memory
from nextwatch.services.use_cases.translation import ReviewTranslations

# The web chat keeps its own history. Taste and watchlist are shared with the terminal.
THREAD_ID = "web"
# "testserver" is the name the test client uses.
LOCAL_HOSTS = ["localhost", "127.0.0.1", "testserver"]


class Chatbot(Protocol):
    def send(
        self, user_id: UserId, thread_id: str, text: str, language: Language = ...
    ) -> Reply: ...

    def pending(
        self, user_id: UserId, thread_id: str, language: Language = ...
    ) -> Reply | None: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class Services:
    chat: Chatbot
    library: Library
    memory: Memory
    reviews: Reviews
    translations: ReviewTranslations


CurrentUser = Annotated[UserId, Depends(current_user)]


def _greeting(language: Language) -> Reply:
    """What a new conversation opens with."""
    options = tuple(option.label for option in starters(language))
    return Reply(say("welcome", language), options)


# Answers are one person's data: not to be kept, framed or guessed at.
HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
}


def _problem(title: str, status: int, **more: object) -> JSONResponse:
    # RFC 9457: one error shape for every failure.
    return JSONResponse(
        {"title": title, "status": status, **more},
        status_code=status,
        media_type="application/problem+json",
    )


def create_app(services: Services) -> FastAPI:
    app = FastAPI(title="NextWatch")
    # Listening locally is not enough: a website can point its own name at this computer.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    # Two messages at once would read and write the same conversation.
    turns: defaultdict[UserId, Lock] = defaultdict(Lock)

    limit = RateLimit()

    @app.middleware("http")
    async def harden(request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        response.headers.update(HEADERS)
        return response

    @app.exception_handler(HTTPException)
    def problem(request: Request, error: HTTPException) -> JSONResponse:
        answer = _problem(error.detail, error.status_code)
        answer.headers.update(error.headers or {})
        return answer

    @app.exception_handler(RequestValidationError)
    def refused(request: Request, error: RequestValidationError) -> JSONResponse:
        # Which fields, never their content.
        fields = sorted({str(problem["loc"][-1]) for problem in error.errors()})
        return _problem("The request is not valid.", 422, fields=fields)

    def answer(user_id: UserId, reply: Reply) -> Answer:
        own = Mine.of(services.memory, user_id)
        cards = [
            Card(**own.summary(title).model_dump(), reason=reason)
            for title_id, reason in reply.cards
            if (title := services.library.get(TitleId(title_id)))
        ]
        return Answer(
            reply=reply.text,
            options=list(reply.options),
            cards=cards,
            unavailable=reply.unavailable,
        )

    def account(user_id: UserId) -> Account:
        name = services.memory.name(user_id)
        if name is None:
            raise HTTPException(404, "There is no account with that ID.")
        language = services.memory.language(user_id)
        last = services.chat.pending(user_id, THREAD_ID, language)
        shown = answer(user_id, last or _greeting(language))
        return Account(id=user_id, name=name, language=language, last=shown)

    def member(user_id: CurrentUser) -> UserId:
        # An ID that was never registered is no account. Only that is checked: building the
        # whole account would load the conversation on every request.
        if services.memory.name(user_id) is None:
            raise HTTPException(404, "There is no account with that ID.")
        return user_id

    app.include_router(
        title_routes(
            services.library,
            services.memory,
            services.reviews,
            member,
            turns,
            limit,
            services.translations,
        )
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        services.library.titles()
        return {"status": "ok"}

    @app.post("/account", status_code=201)
    def create_account(new: NewAccount, response: Response) -> Account:
        user_id = UserId(uuid4())
        services.memory.register(user_id, new.name)
        services.memory.set_language(user_id, new.language)
        remember(response, user_id)
        return account(user_id)

    @app.put("/session")
    def use_account(existing: ExistingAccount, response: Response) -> Account:
        found = account(UserId(existing.id))
        remember(response, UserId(existing.id))
        return found

    @app.get("/session")
    def session(user_id: CurrentUser) -> Account:
        return account(user_id)

    @app.delete("/session", status_code=204)
    def leave(response: Response) -> None:
        response.delete_cookie(COOKIE)

    @app.put("/account/language", status_code=204)
    def choose_language(choice: LanguageChoice, user_id: CurrentUser) -> None:
        account(user_id)
        services.memory.set_language(user_id, choice.language)

    @app.post("/chat/messages")
    def send(message: Message, user_id: CurrentUser) -> Answer:
        account(user_id)
        limit.spend(str(user_id))
        with turns[user_id]:
            language = services.memory.language(user_id)
            reply = services.chat.send(user_id, THREAD_ID, message.text, language)
            return answer(user_id, reply)

    @app.get("/watchlist")
    def watchlist(user_id: CurrentUser) -> list[WatchlistItem]:
        titles = [services.library.get(i) for i in services.memory.watchlist(user_id)]
        return [
            WatchlistItem(id=t.id, name=t.name, year=t.year, kind=t.kind.value) for t in titles if t
        ]

    return app
