"""The only node that writes an appointment."""

from typing import Any
from zoneinfo import ZoneInfo

from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime

from nextchair.agent.graph.state import ConversationState, Session
from nextchair.agent.replies import (
    ALREADY_BOOKED,
    IN_THE_PAST,
    LIMIT_REACHED,
    Replies,
)
from nextchair.services.errors import (
    AppointmentLimitReached,
    CustomerAlreadyBooked,
    PastBooking,
    SlotUnavailable,
)
from nextchair.services.use_cases.availability import Availability
from nextchair.services.use_cases.book import BookAppointment, BookingRequest


class Commit:
    def __init__(self, book: BookAppointment, availability: Availability, zone: ZoneInfo) -> None:
        self._book = book
        self._availability = availability
        self._zone = zone

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        draft, proposal = state.get("draft"), state.get("proposal")
        assert draft and draft.service_id and proposal, "confirm guarantees these"
        replies = Replies(self._availability.catalog(), self._zone)
        done: dict[str, Any] = {"draft": None, "proposal": None, "offered": ()}
        try:
            self._book(
                BookingRequest(
                    runtime.context.customer_id,
                    proposal.offer.professional_id,
                    draft.service_id,
                    proposal.offer.period.start,
                    proposal.idempotency_key,
                )
            )
        except SlotUnavailable as error:
            text = replies.offers(error.alternatives, exact=False, asked_time=True)
            return {
                "proposal": None,
                "offered": error.alternatives,
                "messages": [AIMessage(text)],
            }
        except AppointmentLimitReached:
            return done | {"messages": [AIMessage(LIMIT_REACHED)]}
        except CustomerAlreadyBooked:
            return {"proposal": None, "messages": [AIMessage(ALREADY_BOOKED)]}
        except PastBooking:
            return {"proposal": None, "messages": [AIMessage(IN_THE_PAST)]}
        text = replies.booked(proposal.offer, draft.service_id)
        return done | {"messages": [AIMessage(text)]}
