from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class GigCreate(BaseModel):
    title: str = Field(min_length=5, max_length=150)
    description: str = Field(min_length=20)
    category: str = Field(min_length=2, max_length=100)
    budget: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    deadline: date


class GigResponse(BaseModel):
    id: int
    client_id: int
    title: str
    description: str
    category: str
    budget: Decimal
    deadline: date
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GigApproval(BaseModel):
    status: Literal["approved", "rejected"]