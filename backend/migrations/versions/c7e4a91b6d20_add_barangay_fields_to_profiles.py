"""Add barangay fields to profiles.

Revision ID: c7e4a91b6d20
Revises: b4f5a1c9d2e7
Create Date: 2026-12-05
"""

from alembic import op
import sqlalchemy as sa


revision = "c7e4a91b6d20"
down_revision = "b4f5a1c9d2e7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "profiles",
        sa.Column(
            "barangay_code",
            sa.String(length=20),
            nullable=True,
        ),
    )

    op.add_column(
        "profiles",
        sa.Column(
            "barangay_name",
            sa.String(length=150),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("profiles", "barangay_name")
    op.drop_column("profiles", "barangay_code")