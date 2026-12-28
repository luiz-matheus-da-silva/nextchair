"""Where each turn goes. Plain functions of the state, decided by code."""

from langgraph.graph import END

from nextwatch.agent.graph.state import ConversationState
from nextwatch.agent.schemas.turn import Command
from nextwatch.agent.schemas.understanding import Intent

TITLE_INTENTS = (Intent.RATE, Intent.WATCHLIST, Intent.TITLE_INFO)


def after_read(state: ConversationState) -> str:
    return route(state) if state.get("request") else "understand"


def route(state: ConversationState) -> str:
    request = state["request"]
    assert request, "set by read or understand"
    if request.command is Command.UNDO:
        return "undo"
    if request.change:
        return "save_taste"
    if request.intent in (Intent.RECOMMEND, Intent.MORE):
        # "Something like X" needs to know which X first.
        unresolved = request.matches or request.unknown_title
        return "titles" if unresolved else "recommend"
    if request.intent in TITLE_INTENTS:
        return "titles"
    if request.intent is Intent.TASTE_SHOW:
        return "show_taste"
    if request.intent is Intent.ERASE:
        return "erase"
    return "welcome"


def after_save(state: ConversationState) -> str:
    """ "I love thrillers, suggest one": save first, then recommend."""
    request = state["request"]
    assert request, "set by understand"
    return "recommend" if request.intent in (Intent.RECOMMEND, Intent.MORE) else END
