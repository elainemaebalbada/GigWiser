import re
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


def validate_password_strength(password: str) -> str:
    patterns = [
        (r"[a-z]", "at least one lowercase letter"),
        (r"[A-Z]", "at least one uppercase letter"),
        (r"\d", "at least one number"),
        (r"[^A-Za-z\d]", "at least one special character"),
    ]

    for pattern, requirement in patterns:
        if not re.search(pattern, password):
            raise ValueError(f"Password must contain {requirement}.")

    return password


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

    terms_accepted: bool = Field(...)

    captcha_token: str = Field(
        min_length=1,
        max_length=2048
    )

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        value = value.strip()

        if len(value) < 2:
            raise ValueError(
                "Full name must contain at least 2 characters."
            )

        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, password: str) -> str:
        return validate_password_strength(password)

    @field_validator("terms_accepted")
    @classmethod
    def validate_terms_accepted(cls, accepted: bool) -> bool:
        if not accepted:
            raise ValueError(
                "You must accept the Terms and Conditions and Privacy Policy."
            )

        return accepted


class UserLogin(BaseModel):
    email: EmailStr

    password: str = Field(
        min_length=1,
        max_length=128
    )

    captcha_token: str = Field(
        min_length=1,
        max_length=2048
    )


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


class GoogleLogin(BaseModel):
    credential: str = Field(
        min_length=1,
        max_length=8192
    )

    captcha_token: str = Field(
        min_length=1,
        max_length=2048
    )


class GoogleRegister(BaseModel):
    credential: str = Field(
        min_length=1,
        max_length=8192
    )

    username: str = Field(
        min_length=3,
        max_length=30,
        pattern=r"^[A-Za-z][A-Za-z0-9_]{2,29}$"
    )

    role: Literal["client", "freelancer"] = "freelancer"

    terms_accepted: bool = Field(...)

    captcha_token: str = Field(
        min_length=1,
        max_length=2048
    )

    @field_validator("terms_accepted")
    @classmethod
    def validate_terms_accepted(cls, accepted: bool) -> bool:
        if not accepted:
            raise ValueError(
                "You must accept the Terms and Conditions and Privacy Policy."
            )
        return accepted


class UserUpdate(BaseModel):
    full_name: str = Field(
        min_length=2,
        max_length=150
    )

    username: str = Field(
        min_length=3,
        max_length=30,
        pattern=r"^[A-Za-z][A-Za-z0-9_]{2,29}$"
    )

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        value = value.strip()

        if len(value) < 2:
            raise ValueError(
                "Full name must contain at least 2 characters."
            )

        return value


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=32, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, password: str) -> str:
        return validate_password_strength(password)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, password: str) -> str:
        return validate_password_strength(password)


class MessageResponse(BaseModel):
    message: str