from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProfileUpdate(BaseModel):
    bio: str | None = Field(default=None, max_length=2000)
    location: str | None = Field(default=None, max_length=150)
    profile_picture_url: str | None = Field(default=None, max_length=500)


class ProfileResponse(BaseModel):
    id: int
    user_id: int
    bio: str | None
    location: str | None
    profile_picture_url: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)