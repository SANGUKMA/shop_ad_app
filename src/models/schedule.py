import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, func
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base

PLATFORMS = ("naver_blog", "instagram", "youtube")


class Schedule(Base):
    __tablename__ = "schedules"

    id: Mapped[str] = mapped_column(
        primary_key=True, default=lambda: str(uuid.uuid4())
    )
    platform: Mapped[str] = mapped_column(Enum(*PLATFORMS, name="schedule_platform"))
    content_type: Mapped[str] = mapped_column()
    cron_expression: Mapped[str] = mapped_column()  # "0 10 * * 1,3,5"
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_run_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None
    )
    next_run_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "platform": self.platform,
            "content_type": self.content_type,
            "cron_expression": self.cron_expression,
            "is_active": self.is_active,
            "last_run_at": (
                self.last_run_at.isoformat() if self.last_run_at else None
            ),
            "next_run_at": (
                self.next_run_at.isoformat() if self.next_run_at else None
            ),
        }
