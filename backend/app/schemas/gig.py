from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


def validate_future_deadline(deadline: date):
    today = datetime.now(ZoneInfo("Asia/Manila")).date()

    if deadline <= today:
        raise ValueError("Deadline must be a future date.")


class GigCreate(BaseModel):
    title: str = Field(min_length=5, max_length=150)
    description: str = Field(min_length=20, max_length=10000)
    category: str = Field(min_length=2, max_length=100)
    min_budget: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    max_budget: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    deadline: date

    @field_validator("title", "description", "category")
    @classmethod
    def trim_text(cls, value: str):
        value = value.strip()

        if not value:
            raise ValueError("This field cannot be empty.")

        return value

    @model_validator(mode="after")
    def validate_gig(self):
        if self.max_budget < self.min_budget:
            raise ValueError("Maximum budget must be greater than or equal to minimum budget.")

        validate_future_deadline(self.deadline)

        return self


class GigResponse(BaseModel):
    id: int
    client_id: int
    title: str
    description: str
    category: str
    min_budget: Decimal
    max_budget: Decimal
    deadline: date
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AdminPendingGigResponse(GigResponse):
    client_full_name: str


class ClientPublicInfo(BaseModel):
    full_name: str
    username: str | None = None
    profile_picture_url: str | None = None
    location: str | None = None


class ApprovedGigResponse(GigResponse):
    bid_count: int = 0
    client: ClientPublicInfo


class GigApproval(BaseModel):
    status: Literal["approved", "rejected"]


class GigUpdate(BaseModel):
    title: str = Field(min_length=5, max_length=150)
    description: str = Field(min_length=20, max_length=10000)
    category: str = Field(min_length=2, max_length=100)
    min_budget: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    max_budget: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    deadline: date

    @field_validator("title", "description", "category")
    @classmethod
    def trim_text(cls, value: str):
        value = value.strip()

        if not value:
            raise ValueError("This field cannot be empty.")

        return value

    @model_validator(mode="after")
    def validate_gig(self):
        if self.max_budget < self.min_budget:
            raise ValueError("Maximum budget must be greater than or equal to minimum budget.")

        validate_future_deadline(self.deadline)

        return self