"""The types a checkpoint may contain. LangGraph refuses to rebuild any other class."""

from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

from nextwatch.agent.schemas.turn import Command, Option, Request
from nextwatch.agent.schemas.understanding import Intent
from nextwatch.domain.entities.taste import TasteChange
from nextwatch.domain.entities.title import Kind
from nextwatch.domain.value_objects.language import Language
from nextwatch.domain.value_objects.verdict import Verdict
from nextwatch.domain.value_objects.wishes import Wishes

STATE_TYPES = (Command, Option, Request, Intent, TasteChange, Kind, Wishes, Verdict, Language)


def state_serializer() -> JsonPlusSerializer:
    return JsonPlusSerializer(
        allowed_msgpack_modules=[(kind.__module__, kind.__name__) for kind in STATE_TYPES]
    )
