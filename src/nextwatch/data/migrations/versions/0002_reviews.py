"""Reviews live with the feedback they imply: one row per user and title (FR-33)."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

# All optional: feedback given in the chat has a verdict and nothing else.
STATEMENTS = (
    "ALTER TABLE rating ADD COLUMN stars smallint CHECK (stars BETWEEN 1 AND 5)",
    "ALTER TABLE rating ADD COLUMN review text CHECK (char_length(review) <= 1000)",
    "ALTER TABLE rating ADD COLUMN praised text[] NOT NULL DEFAULT '{}'",
    "ALTER TABLE rating ADD COLUMN criticised text[] NOT NULL DEFAULT '{}'",
    "ALTER TABLE rating ADD CONSTRAINT review_has_stars "
    "CHECK (review IS NULL OR stars IS NOT NULL)",
)


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)
