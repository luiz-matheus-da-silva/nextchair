"""A vector for each title and embedding model (FR-105).

Revision ID: 0010
"""

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    # No fixed size: models differ. No index: an exact search of a few thousand rows is fast.
    op.execute(
        "CREATE TABLE title_embedding ("
        "title_id text NOT NULL REFERENCES title (id) ON DELETE CASCADE, "
        "model text NOT NULL, text_hash text NOT NULL, embedding vector NOT NULL, "
        "PRIMARY KEY (title_id, model))"
    )


def downgrade() -> None:
    op.execute("DROP TABLE title_embedding")
