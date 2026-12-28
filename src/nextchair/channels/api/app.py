"""Routes only: every rule lives behind the conversation and the use cases."""

from collections import defaultdict
from dataclasses import dataclass
from threading import Lock
from typing import Annotated, Protocol
from uuid import uuid4

from fastapi import Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from nextchair.channels.api.account import COOKIE, current_customer, remember
from nextchair.channels.api.schemas import (
    Account,
    ExistingAccount,
    Message,
    NewAccount,
    Reply,
    UpcomingAppointment,
)
from nextchair.domain.value_objects.ids import CustomerId
from nextchair.services.use_cases.availability import Availability
from nextchair.services.use_cases.customers import Customers
from nextchair.services.use_cases.list_upcoming import ListUpcomingAppointments
from nextchair.services.use_cases.profiles import Profiles

# The web chat keeps its own history. The profile and appointments are shared with the terminal.
THREAD_ID = "web"
# "testserver" is the name the test client uses.
LOCAL_HOSTS = ["localhost", "127.0.0.1", "testserver"]


class Chatbot(Protocol):
    def send(self, customer_id: CustomerId, thread_id: str, text: str) -> str: ...

    def pending(self, customer_id: CustomerId, thread_id: str) -> str | None: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class Services:
    chat: Chatbot
    customers: Customers
    profiles: Profiles
    upcoming: ListUpcomingAppointments
    availability: Availability


CurrentCustomer = Annotated[CustomerId, Depends(current_customer)]


def create_app(services: Services) -> FastAPI:
    app = FastAPI(title="NextChair")
    # Listening locally is not enough: a website can point its own name at this computer.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)
    # Two messages at once would read and write the same conversation.
    turns: defaultdict[CustomerId, Lock] = defaultdict(Lock)

    @app.exception_handler(HTTPException)
    def problem(request: Request, error: HTTPException) -> JSONResponse:
        # RFC 9457: one error shape for every failure.
        return JSONResponse(
            {"title": error.detail, "status": error.status_code},
            status_code=error.status_code,
            media_type="application/problem+json",
        )

    @app.exception_handler(RequestValidationError)
    def refused(request: Request, error: RequestValidationError) -> JSONResponse:
        # Which fields, never their content.
        fields = sorted({str(problem["loc"][-1]) for problem in error.errors()})
        return JSONResponse(
            {"title": "The request is not valid.", "status": 422, "fields": fields},
            status_code=422,
            media_type="application/problem+json",
        )

    def account(customer_id: CustomerId) -> Account:
        customer, _ = services.profiles.view(customer_id)
        if customer is None:
            raise HTTPException(404, "There is no account with that ID.")
        pending = services.chat.pending(customer_id, THREAD_ID)
        return Account(id=customer_id, name=customer.name, pending=pending)

    @app.get("/health")
    def health() -> dict[str, str]:
        services.availability.catalog()
        return {"status": "ok"}

    @app.post("/account", status_code=201)
    def create_account(new: NewAccount, response: Response) -> Account:
        customer_id = CustomerId(uuid4())
        services.customers.register(customer_id, new.name)
        remember(response, customer_id)
        return account(customer_id)

    @app.put("/session")
    def use_account(existing: ExistingAccount, response: Response) -> Account:
        found = account(CustomerId(existing.id))
        remember(response, CustomerId(existing.id))
        return found

    @app.get("/session")
    def session(customer_id: CurrentCustomer) -> Account:
        return account(customer_id)

    @app.delete("/session", status_code=204)
    def leave(response: Response) -> None:
        response.delete_cookie(COOKIE)

    @app.post("/chat/messages")
    def send(message: Message, customer_id: CurrentCustomer) -> Reply:
        account(customer_id)
        with turns[customer_id]:
            return Reply(reply=services.chat.send(customer_id, THREAD_ID, message.text))

    @app.get("/appointments")
    def appointments(customer_id: CurrentCustomer) -> list[UpcomingAppointment]:
        catalog = services.availability.catalog()
        names = {s.id: s.name for s in catalog.services}
        people = {p.id: p.name for p in catalog.professionals}
        return [
            UpcomingAppointment(
                id=a.id,
                service=names[a.service_id],
                professional=people[a.professional_id],
                starts_at=a.period.start,
            )
            for a in services.upcoming(customer_id)
        ]

    return app
