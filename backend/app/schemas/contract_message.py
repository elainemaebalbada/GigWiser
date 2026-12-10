
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

from app.schemas.contract import validate_https_url
from app.schemas.contract_message_attachment import (
    ContractMessageAttachmentResponse,
)


class ContractMessageCreate(BaseModel):
    message: str | None = Field(
        default=None,
        max_length=5000,
    )

    external_url: str | None = Field(
        default=None,
        max_length=2000,
    )

    @field_validator("message", "external_url", mode="before")
    @classmethod
    def clean_optional_fields(cls, value):
        if value is None:
            return None

        if isinstance(value, str):
            return value.strip() or None

        return value

    @field_validator("external_url")
    @classmethod
    def validate_external_url(cls, value: str | None) -> str | None:
        if value is None:
            return None

        return validate_https_url(value)


class ContractMessageResponse(BaseModel):
    id: int
    thread_id: int
    sender_id: int
    message: str | None
    external_url: str | None
    created_at: datetime

    attachments: list[ContractMessageAttachmentResponse] = Field(
        default_factory=list
    )

    model_config = ConfigDict(from_attributes=True)
