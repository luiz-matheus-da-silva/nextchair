"""The account's language, and title names and descriptions in the other two (FR-80, FR-84)."""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

STATEMENTS = (
    "ALTER TABLE app_user ADD COLUMN language text NOT NULL DEFAULT 'en' "
    "CHECK (language IN ('en', 'es', 'pt'))",
    "ALTER TABLE title ADD COLUMN name_es text",
    "ALTER TABLE title ADD COLUMN name_pt text",
    "ALTER TABLE title ADD COLUMN description_es text",
    "ALTER TABLE title ADD COLUMN description_pt text",
)


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)
