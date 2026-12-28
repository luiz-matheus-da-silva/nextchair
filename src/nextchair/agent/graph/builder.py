"""The flow of one customer turn (design.md, section 3)."""

from dataclasses import dataclass
from typing import Any

from langchain_core.messages import AIMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from nextchair.agent.graph.routing import after_find, after_gather, after_understand
from nextchair.agent.graph.state import ConversationState, Session
from nextchair.agent.nodes.gather.collect import CollectDetails
from nextchair.agent.nodes.gather.find_slots import FindSlots
from nextchair.agent.nodes.gather.select_appointment import SelectAppointment
from nextchair.agent.nodes.info.answer import Answer
from nextchair.agent.nodes.info.list_appointments import ListAppointments
from nextchair.agent.nodes.info.repeat import Repeat
from nextchair.agent.nodes.profile.commit import CommitProfile
from nextchair.agent.nodes.profile.confirm import ConfirmProfile
from nextchair.agent.nodes.profile.update import UpdateProfile
from nextchair.agent.nodes.understand import Understand
from nextchair.agent.nodes.write.commit import CommitBooking, CommitCancel, CommitReschedule
from nextchair.agent.nodes.write.confirm import Confirm
from nextchair.agent.phrases import NO, normalized
from nextchair.agent.replies import DID_NOT_UNDERSTAND, DROPPED, EXAMPLES, OTHER_TIME


@dataclass(frozen=True, slots=True, kw_only=True)
class Nodes:
    understand: Understand
    collect: CollectDetails
    find: FindSlots
    select: SelectAppointment
    answer: Answer
    list_appointments: ListAppointments
    repeat: Repeat
    update_profile: UpdateProfile
    confirm_profile: ConfirmProfile
    commit_profile: CommitProfile
    confirm: Confirm
    book: CommitBooking
    reschedule: CommitReschedule
    cancel: CommitCancel


def _drop_draft(state: ConversationState) -> dict[str, Any]:
    return {
        "draft": None,
        "proposal": None,
        "ready": False,
        "offered": (),
        "last_question": None,
        "messages": [AIMessage(DROPPED)],
    }


def _new_booking(state: ConversationState) -> dict[str, Any]:
    return {"draft": None, "proposal": None, "ready": False, "offered": (), "choices": ()}


def _fallback(state: ConversationState) -> dict[str, Any]:
    if normalized(str(state["messages"][-1].content)) in NO:
        return {"messages": [AIMessage(OTHER_TIME)]}
    return {"messages": [AIMessage(f"{DID_NOT_UNDERSTAND} {EXAMPLES}")]}  # FR-55


def build_graph(
    nodes: Nodes, checkpointer: BaseCheckpointSaver[str]
) -> CompiledStateGraph[ConversationState, Session, Any, Any]:
    graph = StateGraph(ConversationState, context_schema=Session)
    graph.add_node("understand", nodes.understand)
    graph.add_node("collect_details", nodes.collect)
    graph.add_node("find_slots", nodes.find)
    graph.add_node("select_appointment", nodes.select)
    graph.add_node("answer", nodes.answer)
    graph.add_node("list_appointments", nodes.list_appointments)
    graph.add_node("repeat", nodes.repeat)
    graph.add_node("confirm", nodes.confirm)
    graph.add_node("commit_book", nodes.book)
    graph.add_node("commit_reschedule", nodes.reschedule)
    graph.add_node("commit_cancel", nodes.cancel)
    graph.add_node("drop_draft", _drop_draft)
    graph.add_node("new_booking", _new_booking)
    graph.add_node("update_profile", nodes.update_profile)
    graph.add_node("confirm_profile", nodes.confirm_profile)
    graph.add_node("commit_profile", nodes.commit_profile)
    graph.add_node("fallback", _fallback)

    graph.add_edge(START, "understand")
    graph.add_conditional_edges(
        "understand",
        after_understand,
        [
            "collect_details",
            "select_appointment",
            "answer",
            "list_appointments",
            "drop_draft",
            "new_booking",
            "update_profile",
            "confirm_profile",
            "fallback",
            "repeat",
            "confirm",
            END,
        ],
    )
    for gathering in (
        "collect_details",
        "select_appointment",
        "answer",
        "list_appointments",
        "update_profile",
        "commit_profile",
    ):
        graph.add_conditional_edges(
            gathering,
            after_gather,
            ["collect_details", "find_slots", "confirm", "confirm_profile", END],
        )
    graph.add_conditional_edges("find_slots", after_find, ["confirm", END])
    graph.add_edge("new_booking", "collect_details")
    for last in (
        "commit_book",
        "commit_reschedule",
        "commit_cancel",
        "drop_draft",
        "fallback",
        "repeat",
    ):
        graph.add_edge(last, END)
    return graph.compile(checkpointer=checkpointer)
