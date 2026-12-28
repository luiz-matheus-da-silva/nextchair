"""Entry point for LangGraph Studio (FR-53): `uv run langgraph dev`. For development only."""

from uuid import UUID

from nextwatch import bootstrap
from nextwatch.config import Settings
from nextwatch.domain.value_objects.ids import UserId

# Studio has no sign-in, so everything done there belongs to this one account.
STUDIO_USER = UserId(UUID("00000000-0000-4000-8000-000000000001"))

graph = bootstrap.studio_graph(Settings(), STUDIO_USER)
