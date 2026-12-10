
from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator


ContractStatus = Literal[
    "funded",
    "submitted",
    "approved",
    "ready_for_payout",
    "paid_out",
]


def validate_https_url(value: str) -> str:
    if not value or any(character.isspace() for character in value):
        raise ValueError("Please provide a valid HTTPS URL.")

    try:
        parsed_url = urlsplit(value)
        hostname = parsed_url.hostname

        # Accessing port can raise ValueError for malformed ports.
        parsed_url.port

    except ValueError:
        raise ValueError("Please provide a valid HTTPS URL.")

    if (
        parsed_url.scheme.lower() != "https"
        or not hostname
        or "." not in hostname
        or parsed_url.username is not None
        or parsed_url.password is not None
    ):
        raise ValueError("Please provide a valid HTTPS URL.")

    labels = hostname.rstrip(".").split(".")

    if any(
        not label
        or len(label) > 63
        or not label[0].isalnum()
        or not label[-1].isalnum()
        or not all(character.isalnum() or character == "-" for character in label)
        for label in labels
    ):
        raise ValueError("Please provide a valid HTTPS URL.")

    return value


class ContractSubmit(BaseModel):
    deliverable_url: str = Field(
        min_length=10,
        max_length=2000,
    )

    @field_validator("deliverable_url", mode="before")
    @classmethod
    def normalize_deliverable_url(cls, value):
        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("deliverable_url")
    @classmethod
    def validate_deliverable_url(cls, value: str) -> str:
        return validate_https_url(value)



class ContractGigInfo(BaseModel):
    id: int
    title: str
    category: str
    deadline: date
    status: str


class ContractBidInfo(BaseModel):
    id: int
    proposed_price: Decimal
    proposal: str
    status: str
    created_at: datetime


class ContractParticipantInfo(BaseModel):
    id: int
    full_name: str
    username: str | None = None
    profile_picture_url: str | None = None


class ContractResponse(BaseModel):
    id: int
    gig_id: int
    bid_id: int
    client_id: int
    freelancer_id: int
    agreed_amount: Decimal
    status: ContractStatus
    deliverable_url: str | None
    submitted_at: datetime | None
    approved_at: datetime | None
    ready_for_payout_at: datetime | None
    paid_out_at: datetime | None
    created_at: datetime
    updated_at: datetime

    gig: ContractGigInfo | None = None
    bid: ContractBidInfo | None = None
    client: ContractParticipantInfo | None = None
    freelancer: ContractParticipantInfo | None = None

    model_config = ConfigDict(from_attributes=True)