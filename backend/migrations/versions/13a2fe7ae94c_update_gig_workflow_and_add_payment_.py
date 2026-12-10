"""Update GigWiser gig workflow and add payment integrations.

Revision ID: 13a2fe7ae94c
Revises: ad2897bb3274
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "13a2fe7ae94c"
down_revision: Union[str, Sequence[str], None] = "ad2897bb3274"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Apply the GigWiser workflow and integration schema changes."""

    # 1. Replace the old gig budget with a budget range.
    op.add_column(
        "gigs",
        sa.Column("min_budget", sa.Numeric(10, 2), nullable=True),
    )
    op.add_column(
        "gigs",
        sa.Column("max_budget", sa.Numeric(10, 2), nullable=True),
    )

    op.execute("""
        UPDATE gigs
        SET min_budget = budget,
            max_budget = budget
    """)

    op.alter_column(
        "gigs",
        "min_budget",
        existing_type=sa.Numeric(10, 2),
        nullable=False,
    )
    op.alter_column(
        "gigs",
        "max_budget",
        existing_type=sa.Numeric(10, 2),
        nullable=False,
    )

    op.drop_column("gigs", "budget")

    op.create_check_constraint(
        "ck_gigs_min_budget_positive",
        "gigs",
        "min_budget > 0",
    )
    op.create_check_constraint(
        "ck_gigs_budget_range",
        "gigs",
        "max_budget >= min_budget",
    )

    # 2. Add bid uniqueness and price validation.
    op.create_unique_constraint(
        "uq_bid_gig_freelancer",
        "bids",
        ["gig_id", "freelancer_id"],
    )
    op.create_check_constraint(
        "ck_bids_proposed_price_positive",
        "bids",
        "proposed_price > 0",
    )

    # 3. Update contract foreign keys and lifecycle timestamps.
    for constraint_name, referred_table, local_column in [
        ("contracts_gig_id_fkey", "gigs", "gig_id"),
        ("contracts_bid_id_fkey", "bids", "bid_id"),
        ("contracts_client_id_fkey", "users", "client_id"),
        ("contracts_freelancer_id_fkey", "users", "freelancer_id"),
    ]:
        op.drop_constraint(
            constraint_name,
            "contracts",
            type_="foreignkey",
        )
        op.create_foreign_key(
            constraint_name,
            "contracts",
            referred_table,
            [local_column],
            ["id"],
            ondelete="RESTRICT",
        )

    op.add_column(
        "contracts",
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "contracts",
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "contracts",
        sa.Column(
            "ready_for_payout_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )
    op.add_column(
        "contracts",
        sa.Column("paid_out_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.drop_column("contracts", "payment_status")

    op.create_check_constraint(
        "ck_contracts_agreed_amount_positive",
        "contracts",
        "agreed_amount > 0",
    )

    # 4. Update payments for one checkout session per bid.
    op.add_column(
        "payments",
        sa.Column("bid_id", sa.Integer(), nullable=True),
    )
    op.add_column(
        "payments",
        sa.Column(
            "provider",
            sa.String(length=30),
            nullable=False,
            server_default="paymongo",
        ),
    )
    op.alter_column(
        "payments",
        "provider",
        existing_type=sa.String(length=30),
        server_default=None,
    )

    op.add_column(
        "payments",
        sa.Column("checkout_session_id", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "payments",
        sa.Column("checkout_url", sa.String(length=1000), nullable=True),
    )
    op.add_column(
        "payments",
        sa.Column("provider_payment_id", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "payments",
        sa.Column("idempotency_key", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "payments",
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
    )

    # Backfill any remaining legacy payments before enforcing NOT NULL.
    op.execute("""
        UPDATE payments AS p
        SET bid_id = c.bid_id
        FROM contracts AS c
        WHERE p.contract_id = c.id
          AND p.bid_id IS NULL
    """)

    op.execute("""
        UPDATE payments
        SET idempotency_key = 'legacy-payment-' || id::text
        WHERE idempotency_key IS NULL
    """)

    connection = op.get_bind()

    if connection.execute(
        sa.text("SELECT id FROM payments WHERE bid_id IS NULL LIMIT 1")
    ).first():
        raise RuntimeError(
            "Migration stopped: a remaining payment could not be "
            "matched to a contract bid."
        )

    if connection.execute(
        sa.text("""
            SELECT id
            FROM payments
            WHERE idempotency_key IS NULL
            LIMIT 1
        """)
    ).first():
        raise RuntimeError(
            "Migration stopped: a payment is missing its idempotency key."
        )

    op.alter_column(
        "payments",
        "bid_id",
        existing_type=sa.Integer(),
        nullable=False,
    )
    op.alter_column(
        "payments",
        "idempotency_key",
        existing_type=sa.String(length=255),
        nullable=False,
    )
    op.alter_column(
        "payments",
        "contract_id",
        existing_type=sa.Integer(),
        nullable=True,
    )

    op.drop_constraint(
        "payments_contract_id_fkey",
        "payments",
        type_="foreignkey",
    )
    op.drop_constraint(
        "payments_client_id_fkey",
        "payments",
        type_="foreignkey",
    )

    op.create_foreign_key(
        "payments_bid_id_fkey",
        "payments",
        "bids",
        ["bid_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_foreign_key(
        "payments_contract_id_fkey",
        "payments",
        "contracts",
        ["contract_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_foreign_key(
        "payments_client_id_fkey",
        "payments",
        "users",
        ["client_id"],
        ["id"],
        ondelete="RESTRICT",
    )

    op.create_index("ix_payments_bid_id", "payments", ["bid_id"])
    op.create_index("ix_payments_contract_id", "payments", ["contract_id"])
    op.create_index("ix_payments_client_id", "payments", ["client_id"])

    op.create_unique_constraint(
        "uq_payment_bid",
        "payments",
        ["bid_id"],
    )
    op.create_unique_constraint(
        "payments_checkout_session_id_key",
        "payments",
        ["checkout_session_id"],
    )
    op.create_unique_constraint(
        "uq_payment_provider_payment",
        "payments",
        ["provider_payment_id"],
    )
    op.create_unique_constraint(
        "uq_payment_idempotency_key",
        "payments",
        ["idempotency_key"],
    )
    op.create_check_constraint(
        "ck_payments_amount_positive",
        "payments",
        "amount > 0",
    )

    # 5. Add Supabase Storage object paths.
    op.add_column(
        "profiles",
        sa.Column("profile_picture_path", sa.String(500), nullable=True),
    )
    op.add_column(
        "portfolio_items",
        sa.Column("storage_path", sa.String(500), nullable=True),
    )

    # 6. Contract threads.
    op.create_table(
        "contract_threads",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("contract_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["contract_id"],
            ["contracts.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "contract_id",
            name="uq_contract_thread_contract",
        ),
    )
    op.create_index("ix_contract_threads_id", "contract_threads", ["id"])
    op.create_index(
        "ix_contract_threads_contract_id",
        "contract_threads",
        ["contract_id"],
    )

    # 7. Contract messages.
    op.create_table(
        "contract_messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("thread_id", sa.Integer(), nullable=False),
        sa.Column("sender_id", sa.Integer(), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("external_url", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["thread_id"],
            ["contract_threads.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["sender_id"],
            ["users.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_contract_messages_id", "contract_messages", ["id"])
    op.create_index(
        "ix_contract_messages_thread_id",
        "contract_messages",
        ["thread_id"],
    )
    op.create_index(
        "ix_contract_messages_sender_id",
        "contract_messages",
        ["sender_id"],
    )

    # 8. Message attachments.
    op.create_table(
        "contract_message_attachments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("message_id", sa.Integer(), nullable=False),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("storage_path", sa.String(500), nullable=False),
        sa.Column("mime_type", sa.String(150), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "file_size > 0",
            name="ck_message_attachments_file_size_positive",
        ),
        sa.ForeignKeyConstraint(
            ["message_id"],
            ["contract_messages.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "storage_path",
            name="uq_message_attachment_storage_path",
        ),
    )
    op.create_index(
        "ix_contract_message_attachments_id",
        "contract_message_attachments",
        ["id"],
    )
    op.create_index(
        "ix_contract_message_attachments_message_id",
        "contract_message_attachments",
        ["message_id"],
    )

    # 9. Manual freelancer payouts.
    op.create_table(
        "payouts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("contract_id", sa.Integer(), nullable=False),
        sa.Column("freelancer_id", sa.Integer(), nullable=False),
        sa.Column("processed_by", sa.Integer(), nullable=True),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("payout_method", sa.String(50), nullable=True),
        sa.Column("payout_reference", sa.String(255), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "amount > 0",
            name="ck_payouts_amount_positive",
        ),
        sa.ForeignKeyConstraint(
            ["contract_id"],
            ["contracts.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["freelancer_id"],
            ["users.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["processed_by"],
            ["users.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "contract_id",
            name="uq_payout_contract",
        ),
    )
    op.create_index("ix_payouts_id", "payouts", ["id"])
    op.create_index("ix_payouts_contract_id", "payouts", ["contract_id"])
    op.create_index("ix_payouts_freelancer_id", "payouts", ["freelancer_id"])
    op.create_index("ix_payouts_processed_by", "payouts", ["processed_by"])

    # 10. PayMongo webhook idempotency records.
    op.create_table(
        "processed_webhook_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(30), nullable=False),
        sa.Column("provider_event_id", sa.String(255), nullable=False),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column(
            "processed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "provider_event_id",
            name="uq_processed_webhook_provider_event",
        ),
    )
    op.create_index(
        "ix_processed_webhook_events_id",
        "processed_webhook_events",
        ["id"],
    )


def downgrade() -> None:
    """Refuse automatic downgrade because no reverse migration is implemented."""

    raise RuntimeError(
        "This migration does not support automatic downgrade. "
        "Restore from a verified database backup if rollback is required."
    )
