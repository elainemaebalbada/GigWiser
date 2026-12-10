from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class PortfolioCreate(BaseModel):
    title: str = Field(
        min_length=2,
        max_length=150,
    )

    description: str | None = Field(
        default=None,
        max_length=2000,
    )

    @field_validator("title", mode="before")
    @classmethod
    def normalize_title(cls, value):
        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("description", mode="before")
    @classmethod
    def normalize_description(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None

        return value


class PortfolioUpdate(BaseModel):
    title: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )

    description: str | None = Field(
        default=None,
        max_length=2000,
    )

    @field_validator("title", mode="before")
    @classmethod
    def normalize_title(cls, value):
        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("description", mode="before")
    @classmethod
    def normalize_description(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None

        return value

    @model_validator(mode="after")
    def prevent_null_required_fields(self):
        if "title" in self.model_fields_set and self.title is None:
            raise ValueError("Title cannot be null.")

        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")

        return self


class PortfolioResponse(BaseModel):
    id: int
    user_id: int
    title: str
    description: str | None
    file_url: str
    storage_path: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PublicPortfolioResponse(BaseModel):
    id: int
    user_id: int
    title: str
    description: str | None
    file_url: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)