import re
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


class UserRegister(BaseModel):
    full_name: str = Field(
        min_length=2,
        max_length=150
    )

    username: str = Field(
        min_length=3,
        max_length=30,
        pattern=r"^[A-Za-z][A-Za-z0-9_]{2,29}$"
    )

    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=128
    )

    role: Literal["client", "freelancer"] = "freelancer"

    @field_validator("password")
    @classmethod
    def validate_password(cls, password: str) -> str:
        patterns = [
            (r"[a-z]", "at least one lowercase letter"),
            (r"[A-Z]", "at least one uppercase letter"),
            (r"\d", "at least one number"),
            (r"[^A-Za-z\d]", "at least one special character")
        ]

        for pattern, requirement in patterns:
            if not re.search(pattern, password):
                raise ValueError(
                    f"Password must contain {requirement}."
                )

        return password


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    full_name: str
    username: str | None
    email: EmailStr
    role: str

    model_config = {"from_attributes": True}