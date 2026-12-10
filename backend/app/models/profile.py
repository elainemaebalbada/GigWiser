from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    JSON,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    bio: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    location: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    profile_picture_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    profile_picture_path: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    skills: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
        server_default=text("'[]'"),
    )

    province_code: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    province_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    city_code: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    city_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    barangay_code: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    barangay_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )