from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class Contract(Base):
    __tablename__ = "contracts"

    __table_args__ = (
        UniqueConstraint("gig_id", name="uq_contract_gig"),
        UniqueConstraint("bid_id", name="uq_contract_bid"),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    gig_id: Mapped[int] = mapped_column(
        ForeignKey("gigs.id", ondelete="CASCADE"),
        nullable=False
    )

    bid_id: Mapped[int] = mapped_column(
        ForeignKey("bids.id", ondelete="CASCADE"),
        nullable=False
    )

    client_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    freelancer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    agreed_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="pending_payment"
    )

    payment_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="unpaid"
    )

    deliverable_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )