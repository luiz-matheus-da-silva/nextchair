"""Professionals a customer does not want to be offered (FR-41)."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # A table and not an array, so that the database checks the professional exists. Rows go
    # with the profile when the customer's data is erased (FR-45).
    op.execute("""
        CREATE TABLE customer_avoided_professional (
            customer_id uuid NOT NULL REFERENCES customer_profile ON DELETE CASCADE,
            professional_id uuid NOT NULL REFERENCES professional ON DELETE CASCADE,
            PRIMARY KEY (customer_id, professional_id)
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE customer_avoided_professional")
