"""Store freelancer-confirmed GCash details per contract.

Revision ID: ae8d571c3f42
Revises: 0ff356dcda28
"""

import sqlalchemy as sa
from alembic import op

revision = "ae8d571c3f42"
down_revision = "0ff356dcda28"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("contracts", sa.Column("gcash_account_name", sa.String(150)))
    op.add_column("contracts", sa.Column("gcash_mobile_number", sa.String(11)))


def downgrade():
    op.drop_column("contracts", "gcash_mobile_number")
    op.drop_column("contracts", "gcash_account_name")