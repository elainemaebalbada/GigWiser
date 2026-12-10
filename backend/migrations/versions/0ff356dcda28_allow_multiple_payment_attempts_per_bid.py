
"""Allow multiple payment attempts per bid.

Revision ID: 0ff356dcda28
Revises: c5fe99036cd8
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0ff356dcda28"
down_revision: Union[str, Sequence[str], None] = "c5fe99036cd8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Allow historical payment attempts while preventing duplicate pending attempts."""

    # Remove the previous one-payment-per-bid restriction.
    op.drop_constraint(
        "uq_payment_bid",
        "payments",
        type_="unique",
    )

    # A bid can have multiple historical attempts, but only one
    # payment attempt with pending status at a time.
    op.create_index(
        "uq_payment_bid_pending",
        "payments",
        ["bid_id"],
        unique=True,
        postgresql_where=sa.text("status = 'pending'"),
    )


def downgrade() -> None:
    """Restore one-payment-per-bid restriction when safe."""

    connection = op.get_bind()

    duplicate_bid = connection.execute(
        sa.text("""
            SELECT bid_id
            FROM payments
            GROUP BY bid_id
            HAVING COUNT(*) > 1
            LIMIT 1
        """)
    ).first()

    if duplicate_bid:
        raise RuntimeError(
            "Cannot downgrade: multiple payment attempts exist for "
            "at least one bid. Resolve duplicate payment records first."
        )

    op.drop_index(
        "uq_payment_bid_pending",
        table_name="payments",
    )

    op.create_unique_constraint(
        "uq_payment_bid",
        "payments",
        ["bid_id"],
    )
