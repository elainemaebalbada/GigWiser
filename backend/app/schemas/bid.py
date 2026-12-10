from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.schemas.gig import GigResponse

class BidCreate(BaseModel):
    gig_id: int = Field(gt=0)

    proposed_price: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2,
    )

    proposal: str = Field(
        min_length=20,
        max_length=5000,
    )

    @field_validator("proposal", mode="before")
    @classmethod
    def strip_proposal(cls, value):
        if isinstance(value, str):
            return value.strip()

        return value

class BidUpdate(BaseModel):
    proposed_price: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=10,
        decimal_places=2,
    )

    proposal: str | None = Field(
        default=None,
        min_length=20,
        max_length=5000,
    )

    @field_validator("proposal", mode="before")
    @classmethod
    def strip_proposal(cls, value):
        if isinstance(value, str):
            return value.strip()

        return value

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")

        if (
            "proposed_price" in self.model_fields_set
            and self.proposed_price is None
        ):
            raise ValueError("Proposed price cannot be null.")

        if (
            "proposal" in self.model_fields_set
            and self.proposal is None
        ):
            raise ValueError("Proposal cannot be null.")

        return self

class BidResponse(BaseModel):
    id: int
    gig_id: int
    freelancer_id: int
    proposed_price: Decimal
    proposal: str
    status: str
    created_at: datetime
    updated_at: datetime
    gig_title: str | None = None

    model_config = ConfigDict(from_attributes=True)

class MyBidResponse(BidResponse):
    gig: GigResponse

class BidDecision(BaseModel):
    status: Literal["selected", "rejected"]