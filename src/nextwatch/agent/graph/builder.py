"""The flow of one turn (design.md, section 3)."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from nextwatch.agent.graph.routing import after_read, after_save, route
from nextwatch.agent.graph.state import ConversationState, Session
from nextwatch.agent.nodes.memory import Erase, SaveTaste, ShowTaste, Undo
from nextwatch.agent.nodes.read import ReadShortcut
from nextwatch.agent.nodes.recommend import Recommend
from nextwatch.agent.nodes.titles import Titles
from nextwatch.agent.nodes.understand import Understand
from nextwatch.agent.nodes.welcome import Welcome


@dataclass(frozen=True, slots=True, kw_only=True)
class Nodes:
    read: ReadShortcut
    understand: Understand
    save_taste: SaveTaste
    recommend: Recommend
    titles: Titles
    show_taste: ShowTaste
    erase: Erase
    undo: Undo
    welcome: Welcome


ACTIONS = ["recommend", "titles", "show_taste", "erase", "undo", "welcome"]


def build_graph(
    nodes: Nodes,
    checkpointer: BaseCheckpointSaver[str] | None,
    *,
    default_session: Session | None = None,
) -> CompiledStateGraph[ConversationState, Session, Any, Any]:
    # Studio's server fills a declared context with no arguments, which a Session cannot accept.
    graph: StateGraph[ConversationState, Session] = StateGraph(
        ConversationState, context_schema=None if default_session else Session
    )

    def with_session(node: Callable[..., Any]) -> Callable[..., Any]:
        if default_session is None:
            return node

        def run(state: ConversationState, runtime: Runtime[Session]) -> Any:
            if runtime.context is None:
                runtime = runtime.override(context=default_session)
            return node(state, runtime)

        return run

    graph.add_node("read", nodes.read)
    graph.add_node("understand", nodes.understand)
    graph.add_node("save_taste", with_session(nodes.save_taste))
    graph.add_node("recommend", with_session(nodes.recommend))
    graph.add_node("titles", with_session(nodes.titles))
    graph.add_node("show_taste", with_session(nodes.show_taste))
    graph.add_node("erase", with_session(nodes.erase))
    graph.add_node("undo", with_session(nodes.undo))
    graph.add_node("welcome", nodes.welcome)

    graph.add_edge(START, "read")
    graph.add_conditional_edges("read", after_read, ["understand", *ACTIONS])
    graph.add_conditional_edges("understand", route, ["save_taste", *ACTIONS])
    graph.add_conditional_edges("save_taste", after_save, ["recommend", END])
    for name in ACTIONS:
        graph.add_edge(name, END)
    return graph.compile(checkpointer=checkpointer)
