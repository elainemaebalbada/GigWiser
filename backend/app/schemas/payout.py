from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


class GCashDetails(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    account_name: str = Field(min_length=2, max_length=150)
    mobile_number: str = Field(pattern=r"^09[0-9]{9}$")


class FreelancerPayoutRequest(BaseModel):
    id: int
    gig_title: str
    amount: Decimal
    confirmed: GCashDetails | None


class FreelancerPayoutRequests(BaseModel):
    requests: list[FreelancerPayoutRequest]
    previous: GCashDetails | None


class PayoutProcess(BaseModel):
    payout_method: str = Field(
        min_length=2,
        max_length=50,
    )

    payout_reference: str = Field(
        min_length=1,
        max_length=255,
    )

    notes: str | None = Field(
        default=None,
        max_length=2000,
    )

    @field_validator(
        "payout_method",
        "payout_reference",
        mode="before",
    )
    @classmethod
    def clean_required_fields(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("notes", mode="before")
    @classmethod
    def clean_notes(cls, value):
        if isinstance(value, str):
            return value.strip() or None
        return value


# ADMIN RESPONSE DETAILS

class AdminFreelancerSummary(BaseModel):
    id: int
    full_name: str
    username: str


class AdminGigSummary(BaseModel):
    id: int
    title: str


class AdminPayoutContractResponse(BaseModel):
    id: int
    gig_id: int
    bid_id: int
    client_id: int
    freelancer_id: int
    agreed_amount: Decimal
    status: Literal[
        "funded",
        "submitted",
        "approved",
        "ready_for_payout",
        "paid_out",
    ]
    deliverable_url: str | None
    submitted_at: datetime | None
    approved_at: datetime | None
    ready_for_payout_at: datetime | None
    paid_out_at: datetime | None
    created_at: datetime
    updated_at: datetime

    freelancer: AdminFreelancerSummary
    gig: AdminGigSummary
    gcash: GCashDetails | None = None

    model_config = ConfigDict(from_attributes=True)


# ADMIN PAYOUT HISTORY RESPONSE

class AdminPayoutResponse(BaseModel):
    id: int
    contract_id: int
    freelancer_id: int
    processed_by: int | None
    amount: Decimal
    payout_method: str | None
    payout_reference: str | None
    status: Literal["pending", "paid", "failed"]
    notes: str | None
    paid_at: datetime | None
    created_at: datetime
    updated_at: datetime

    freelancer: AdminFreelancerSummary
    gig: AdminGigSummary

    model_config = ConfigDict(from_attributes=True)


# EXISTING PAYOUT RESPONSES

class PayoutResponse(BaseModel):
    id: int
    contract_id: int
    freelancer_id: int
    processed_by: int | None
    amount: Decimal
    payout_method: str | None
    payout_reference: str | None
    status: Literal["pending", "paid", "failed"]
    notes: str | None
    paid_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FreelancerPayoutResponse(BaseModel):
    id: int
    contract_id: int
    amount: Decimal
    payout_method: str | None
    payout_reference: str | None
    status: Literal["pending", "paid", "failed"]
    paid_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)