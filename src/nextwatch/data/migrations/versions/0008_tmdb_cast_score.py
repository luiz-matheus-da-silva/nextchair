"""TMDB's cast in billing order and its audience score (FR-91, FR-92)."""

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE person DROP COLUMN photo")
    # NULL or empty: the credits from Wikidata are used.
    op.execute("ALTER TABLE title ADD COLUMN credits jsonb NOT NULL DEFAULT '[]'")
    op.execute(
        "ALTER TABLE title ADD COLUMN score real, ADD COLUMN votes integer NOT NULL DEFAULT 0"
    )
    op.execute("ALTER TABLE title ADD COLUMN original_language text")
    # Everything the source answered, apart so that reading the catalogue stays light.
    op.execute(
        "CREATE TABLE title_source (title_id text PRIMARY KEY REFERENCES title(id) "
        "ON DELETE CASCADE, data jsonb NOT NULL, fetched_at timestamptz NOT NULL DEFAULT now())"
    )
    # Ask about every title again, to fill the new columns.
    op.execute("UPDATE title SET poster = NULL")


def downgrade() -> None:
    op.execute("DROP TABLE title_source")
    for column in ("credits", "score", "votes", "original_language"):
        op.execute(f"ALTER TABLE title DROP COLUMN {column}")
    op.execute("ALTER TABLE person ADD COLUMN photo text")
