"""Translations of public reviews, kept so that each is asked once (FR-103).

Revision ID: 0009
"""

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "CREATE TABLE review_translation (text_hash text NOT NULL, language text NOT NULL, "
        "translated text NOT NULL, created_at timestamptz NOT NULL DEFAULT now(), "
        "PRIMARY KEY (text_hash, language))"
    )


def downgrade() -> None:
    op.execute("DROP TABLE review_translation")
