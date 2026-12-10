from datetime import datetime

from sqlalchemy import String, DateTime, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    full_name: Mapped[str] = mapped_column(String(150), nullable=False)

    username: Mapped[str | None] = mapped_column(
        String(30), unique=True, index=True, nullable=True
    )

    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False
    )

    password_hash: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    google_sub: Mapped[str | None] = mapped_column(
        String(255), unique=True, index=True, nullable=True
    )

    role: Mapped[str] = mapped_column(
        String(20), nullable=False, default="freelancer"
    )

    terms_accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    terms_version: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )

    token_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )