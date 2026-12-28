"""The flow of one customer turn (design.md, section 3)."""

from typing import Any

from langchain_core.messages import AIMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from nextchair.agent.graph.state import ConversationState, Session
from nextchair.agent.nodes.collect import CollectDetails
from nextchair.agent.nodes.commit import Commit
from nextchair.agent.nodes.confirm import Confirm
from nextchair.agent.nodes.find_slots import FindSlots
from nextchair.agent.nodes.understand import Understand
from nextchair.agent.replies import DROPPED, NOT_YET
from nextchair.agent.schemas.understanding import Intent


def _route(state: ConversationState) -> str:
    request = state["request"]
    if request.intent is Intent.BOOK or request.customer_name or request.choice:
        return "collect_details"
    if request.intent is Intent.OTHER:
        return END  # understand already replied
    if state.get("draft"):
        if request.intent is Intent.CANCEL:
            return "drop_draft"
        # Nothing is booked yet, so "move it to 4pm" changes the draft (FR-15). Small models
        # often call this a reschedule.
        if request.intent is Intent.RESCHEDULE and (
            request.day or request.at or request.time_of_day
        ):
            return "collect_details"
    return "not_yet"


def _after_collect(state: ConversationState) -> str:
    draft = state.get("draft")
    # A question added by collect_details ends the turn.
    asked = isinstance(state["messages"][-1], AIMessage)
    return END if asked or not draft else "find_slots"


def _after_find(state: ConversationState) -> str:
    asked = isinstance(state["messages"][-1], AIMessage)
    return "confirm" if state.get("proposal") and not asked else END


def _drop_draft(state: ConversationState) -> dict[str, Any]:
    return {"draft": None, "proposal": None, "offered": (), "messages": [AIMessage(DROPPED)]}


def _not_yet(state: ConversationState) -> dict[str, Any]:
    return {"messages": [AIMessage(NOT_YET)]}  # Replaced in T23.


def build_graph(
    *,
    understand: Understand,
    collect: CollectDetails,
    find: FindSlots,
    confirm: Confirm,
    commit: Commit,
    checkpointer: BaseCheckpointSaver[str],
) -> CompiledStateGraph[ConversationState, Session, Any, Any]:
    graph = StateGraph(ConversationState, context_schema=Session)
    graph.add_node("understand", understand)
    graph.add_node("collect_details", collect)
    graph.add_node("find_slots", find)
    graph.add_node("confirm", confirm)
    graph.add_node("commit", commit)
    graph.add_node("drop_draft", _drop_draft)
    graph.add_node("not_yet", _not_yet)

    graph.add_edge(START, "understand")
    graph.add_conditional_edges(
        "understand", _route, ["collect_details", "drop_draft", "not_yet", END]
    )
    graph.add_conditional_edges("collect_details", _after_collect, ["find_slots", END])
    graph.add_conditional_edges("find_slots", _after_find, ["confirm", END])
    for last in ("commit", "drop_draft", "not_yet"):
        graph.add_edge(last, END)
    return graph.compile(checkpointer=checkpointer)
