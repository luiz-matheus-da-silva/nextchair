"""Summaries from Wikipedia, one per language (FR-79)."""

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE title ADD COLUMN synopses jsonb NOT NULL DEFAULT '{}'")
