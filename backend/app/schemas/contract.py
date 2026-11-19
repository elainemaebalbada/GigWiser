from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ContractCreate(BaseModel):
    bid_id: int = Field(gt=0)


class ContractResponse(BaseModel):
    id: int
    gig_id: int
    bid_id: int
    client_id: int
    freelancer_id: int
    agreed_amount: Decimal
    status: str
    payment_status: str
    deliverable_url: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)