from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class BidCreate(BaseModel):
    gig_id: int = Field(gt=0)
    proposed_price: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2
    )
    proposal: str = Field(min_length=20)


class BidResponse(BaseModel):
    id: int
    gig_id: int
    freelancer_id: int
    proposed_price: Decimal
    proposal: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class BidDecision(BaseModel):
    status: Literal["accepted", "rejected"]