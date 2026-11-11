"""
ORM models. Each class = one database table.
"""
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class Link(Base):
    __tablename__ = "links"

    # Auto-incrementing integer. We turn this number into the short code (base-62).
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Filled right after insert (we need the id first). unique + index => fast lookups on redirect.
    short_code: Mapped[str | None] = mapped_column(String(16), unique=True, index=True, nullable=True)

    # 2048 is the practical max URL length most browsers accept.
    long_url: Mapped[str] = mapped_column(String(2048), nullable=False)

    # server_default=func.now(): the DATABASE stamps the time, not Python. Single source of truth.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
