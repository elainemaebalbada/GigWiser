from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class Contract(Base):
    __tablename__ = "contracts"

    __table_args__ = (
        UniqueConstraint(
            "gig_id",
            name="uq_contract_gig",
        ),
        UniqueConstraint(
            "bid_id",
            name="uq_contract_bid",
        ),
        CheckConstraint(
            "agreed_amount > 0",
            name="ck_contracts_agreed_amount_positive",
        ),
    )

    gcash_account_name: Mapped[str | None] = mapped_column(String(150))
    gcash_mobile_number: Mapped[str | None] = mapped_column(String(11))

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    gig_id: Mapped[int] = mapped_column(
        ForeignKey("gigs.id", ondelete="RESTRICT"),
        nullable=False,
    )

    bid_id: Mapped[int] = mapped_column(
        ForeignKey("bids.id", ondelete="RESTRICT"),
        nullable=False,
    )

    client_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    freelancer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    agreed_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="funded",
    )

    deliverable_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    submitted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    ready_for_payout_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    paid_out_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )