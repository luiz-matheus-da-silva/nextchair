"""The TMDB ID from Wikidata, and the poster path TMDB gives for it (FR-70)."""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE title ADD COLUMN tmdb_id integer")
    op.execute("ALTER TABLE title ADD COLUMN poster text")
