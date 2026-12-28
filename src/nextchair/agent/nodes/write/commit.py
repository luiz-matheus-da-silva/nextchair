"""The only nodes that write appointments. Each one performs one action."""

from typing import Any

from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime

from nextchair.agent.graph.state import ConversationState, Session
from nextchair.agent.nodes.context import Shop
from nextchair.agent.replies import (
    ALREADY_BOOKED,
    IN_THE_PAST,
    LIMIT_REACHED,
    NO_APPOINTMENTS,
    OUTDATED,
    TOO_LATE,
    Replies,
)
from nextchair.agent.schemas.booking import Draft, Proposal
from nextchair.domain.errors import DomainError, InvalidTransition
from nextchair.services.errors import (
    AppointmentLimitReached,
    AppointmentNotFound,
    ConcurrencyConflict,
    CustomerAlreadyBooked,
    PastBooking,
    SlotUnavailable,
    TooLateToChange,
)
from nextchair.services.use_cases.book import BookAppointment, BookingRequest
from nextchair.services.use_cases.cancel import CancelAppointment
from nextchair.services.use_cases.reschedule import RescheduleAppointment, RescheduleRequest

MESSAGES: dict[type[DomainError], str] = {
    AppointmentLimitReached: LIMIT_REACHED,
    AppointmentNotFound: NO_APPOINTMENTS,
    ConcurrencyConflict: OUTDATED,
    CustomerAlreadyBooked: ALREADY_BOOKED,
    InvalidTransition: OUTDATED,
    PastBooking: IN_THE_PAST,
    TooLateToChange: TOO_LATE,
}


class CommitNode:
    """Runs one write and turns a refused one into a reply. Subclasses say what to write."""

    def __init__(self, shop: Shop) -> None:
        self._shop = shop

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        draft, proposal = state.get("draft"), state.get("proposal")
        assert draft and draft.service_id and proposal, "confirm guarantees these"
        replies = self._shop.replies()
        done: dict[str, Any] = {
            "draft": None,
            "proposal": None,
            "ready": False,
            "offered": (),
            "last_question": None,
        }
        try:
            text = self._write(replies, draft, proposal, runtime.context)
        except SlotUnavailable as error:
            # The draft stays, so that picking an alternative continues the same change.
            offers = replies.offers(
                error.alternatives, "That time was just taken. The closest times are:"
            )
            return {
                "proposal": None,
                "ready": False,
                "offered": error.alternatives,
                "messages": [AIMessage(offers)],
            }
        except DomainError as error:
            if type(error) not in MESSAGES:
                raise
            return done | {"messages": [AIMessage(MESSAGES[type(error)])]}
        return done | {"messages": [AIMessage(text)]}

    def _write(self, replies: Replies, draft: Draft, proposal: Proposal, session: Session) -> str:
        raise NotImplementedError


class CommitBooking(CommitNode):
    def __init__(self, shop: Shop, book: BookAppointment) -> None:
        super().__init__(shop)
        self._book = book

    def _write(self, replies: Replies, draft: Draft, proposal: Proposal, session: Session) -> str:
        assert draft.service_id
        self._book(
            BookingRequest(
                session.customer_id,
                proposal.offer.professional_id,
                draft.service_id,
                proposal.offer.period.start,
                proposal.idempotency_key,
            )
        )
        return replies.booked(proposal.offer, draft.service_id)


class CommitReschedule(CommitNode):
    def __init__(self, shop: Shop, reschedule: RescheduleAppointment) -> None:
        super().__init__(shop)
        self._reschedule = reschedule

    def _write(self, replies: Replies, draft: Draft, proposal: Proposal, session: Session) -> str:
        assert draft.service_id and draft.appointment_id and draft.version
        self._reschedule(
            RescheduleRequest(
                session.customer_id,
                draft.appointment_id,
                proposal.offer.period.start,
                draft.version,
                proposal.offer.professional_id,
            )
        )
        return replies.moved(proposal.offer, draft.service_id)


class CommitCancel(CommitNode):
    def __init__(self, shop: Shop, cancel: CancelAppointment) -> None:
        super().__init__(shop)
        self._cancel = cancel

    def _write(self, replies: Replies, draft: Draft, proposal: Proposal, session: Session) -> str:
        assert draft.service_id and draft.appointment_id and draft.version
        self._cancel(session.customer_id, draft.appointment_id, expected_version=draft.version)
        return replies.cancelled(proposal.offer, draft.service_id)
