from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProfileUpdate(BaseModel):
    bio: str | None = Field(
        default=None,
        max_length=2000,
    )

    location: str | None = Field(
        default=None,
        max_length=150,
    )

    skills: list[str] | None = Field(
        default=None,
        max_length=30,
    )

    province_code: str | None = Field(
        default=None,
        max_length=20,
    )

    province_name: str | None = Field(
        default=None,
        max_length=150,
    )

    city_code: str | None = Field(
        default=None,
        max_length=20,
    )

    city_name: str | None = Field(
        default=None,
        max_length=150,
    )

    barangay_code: str | None = Field(
        default=None,
        max_length=20,
    )

    barangay_name: str | None = Field(
        default=None,
        max_length=150,
    )

    @field_validator(
        "bio",
        "location",
        "province_code",
        "province_name",
        "city_code",
        "city_name",
        "barangay_code",
        "barangay_name",
        mode="before",
    )
    @classmethod
    def normalize_optional_text(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None

        return value

    @field_validator("skills", mode="before")
    @classmethod
    def normalize_skills(cls, value):
        if value is None:
            return None

        if isinstance(value, list):
            normalized = []

            for skill in value:
                if isinstance(skill, str):
                    skill = skill.strip()

                    if not skill:
                        raise ValueError(
                            "Skills cannot contain blank entries."
                        )

                    if len(skill) > 50:
                        raise ValueError(
                            "Each skill must not exceed 50 characters."
                        )

                normalized.append(skill)

            return normalized

        return value


class ProfileResponse(BaseModel):
    id: int
    user_id: int
    bio: str | None
    location: str | None
    profile_picture_url: str | None
    profile_picture_path: str | None
    skills: list[str]
    province_code: str | None
    province_name: str | None
    city_code: str | None
    city_name: str | None
    barangay_code: str | None
    barangay_name: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PublicFreelancerProfileResponse(BaseModel):
    user_id: int
    full_name: str
    username: str | None
    bio: str | None
    location: str | None
    profile_picture_url: str | None
    skills: list[str]
    province_name: str | None
    city_name: str | None
    barangay_name: str | None

    model_config = ConfigDict(from_attributes=True)