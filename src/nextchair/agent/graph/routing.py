"""Where each turn goes. Plain functions of the state, decided by code."""

from langgraph.graph import END

from nextchair.agent.graph.state import ConversationState
from nextchair.agent.schemas.booking import Action
from nextchair.agent.schemas.understanding import CustomerRequest, Intent


def after_understand(state: ConversationState) -> str:
    request = state["request"]
    draft = state.get("draft")
    picking = bool(draft and draft.action is not Action.BOOK and not draft.appointment_id)
    pending = bool(state.get("ready") and state.get("proposal"))

    changing = bool(state.get("change"))

    if request.bare == "any_time":
        return "collect_details"
    if request.bare:
        if changing:
            return "confirm_profile"
        if pending:
            return "confirm"
        if request.bare == "greeting":
            return END  # already welcomed
        return "repeat" if request.bare == "clarify" else "fallback"
    # Nothing understood: repeat what is waiting for an answer, or say so (FR-55).
    if request.intent is Intent.OTHER and not (request.customer_name or request.choice):
        if changing:
            return "confirm_profile"
        if pending:
            return "confirm"
        return "fallback" if draft else END
    if request.intent is Intent.PROFILE_UPDATE:
        answering = request.customer_name or request.choice
        if request.profile_view or request.profile_change or not answering:
            return "update_profile"
    # "book" is not an answer to "cancel it?". A named service starts a new booking.
    if request.intent is Intent.BOOK and draft and draft.action is Action.CANCEL:
        if request.service_id:
            return "new_booking"
        if pending:
            return "confirm"
    if request.intent is Intent.LIST:
        return "list_appointments"
    if request.intent is Intent.QUESTION:
        return "answer"
    if request.intent is Intent.CANCEL:
        # "never mind" while booking drops the draft; nothing exists to cancel.
        # Pointing at one ("the second", "friday") means an appointment, not the draft.
        booking = bool(draft and draft.action is Action.BOOK)
        pointing = bool(request.choice or request.day)
        return "drop_draft" if booking and not pointing else "select_appointment"
    if request.intent is Intent.RESCHEDULE:
        # Nothing is booked yet, so "move it to 4pm" changes the draft (FR-15). Small models
        # often call this a reschedule.
        if draft and draft.action is Action.BOOK and _has_detail(request):
            return "collect_details"
        if draft and draft.action is Action.RESCHEDULE and draft.appointment_id:
            return "collect_details"
        return "select_appointment"
    if picking and (request.choice or request.day):
        return "select_appointment"
    if request.intent is Intent.BOOK or request.customer_name or request.choice:
        # Naming another service starts a new booking.
        if draft and draft.action is not Action.BOOK and _new_service(request, state):
            return "new_booking"
        return "collect_details"
    return "fallback" if draft else END


def after_gather(state: ConversationState) -> str:
    """After a node that may leave something ready to search for or to confirm."""
    draft = state.get("draft")
    if state.get("change"):
        return "confirm_profile"
    if state.get("ready"):
        return "confirm" if state.get("proposal") else "find_slots"
    if draft and draft.action is Action.RESCHEDULE and draft.appointment_id:
        # A freshly selected appointment still needs its new time.
        return "collect_details" if state["messages"][-1].type == "human" else END
    return END


def after_find(state: ConversationState) -> str:
    return "confirm" if state.get("ready") else END


def _has_detail(request: CustomerRequest) -> bool:
    return bool(request.day or request.at or request.time_of_day or request.professional_id)


def _new_service(request: CustomerRequest, state: ConversationState) -> bool:
    draft = state.get("draft")
    return bool(draft and request.service_id and request.service_id != draft.service_id)
