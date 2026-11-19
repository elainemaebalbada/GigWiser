from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PaymentCreate(BaseModel):
    contract_id: int = Field(gt=0)


class PaymentResponse(BaseModel):
    id: int
    contract_id: int
    client_id: int
    amount: Decimal
    payment_reference: str | None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)