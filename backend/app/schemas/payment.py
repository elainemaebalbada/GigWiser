
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


PaymentStatus = Literal["pending", "paid", "expired"]


class PaymentCreate(BaseModel):
    bid_id: int = Field(gt=0)


class PaymentResponse(BaseModel):
    id: int
    bid_id: int
    contract_id: int | None
    client_id: int
    amount: Decimal
    provider: str
    checkout_session_id: str | None
    checkout_url: str | None
    payment_reference: str | None
    provider_payment_id: str | None
    status: PaymentStatus
    paid_at: datetime | None
    created_at: datetime
    updated_at: datetime

    gig_title: str | None = None
    freelancer_name: str | None = None

    model_config = ConfigDict(from_attributes=True)


class FreelancerPaymentResponse(BaseModel):
    id: int
    bid_id: int
    contract_id: int | None
    amount: Decimal
    provider: str
    status: PaymentStatus
    paid_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)