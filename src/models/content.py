import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Enum, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base

PLATFORMS = ("naver_blog", "instagram", "youtube")
STATUSES = ("draft", "generating", "reviewing", "approved", "rejected", "publishing", "published")


class Content(Base):
    __tablename__ = "contents"

    id: Mapped[str] = mapped_column(
        primary_key=True, default=lambda: str(uuid.uuid4())
    )
    platform: Mapped[str] = mapped_column(Enum(*PLATFORMS, name="platform_enum"))
    content_type: Mapped[str] = mapped_column()  # 시술후기, 카드뉴스, 숏츠 등
    title: Mapped[str] = mapped_column(Text, default="")
    body: Mapped[str] = mapped_column(Text, default="")
    media_paths: Mapped[dict | None] = mapped_column(JSON, default=None)
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON, default=None)
    status: Mapped[str] = mapped_column(
        Enum(*STATUSES, name="status_enum"), default="draft"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None
    )
    published_url: Mapped[str | None] = mapped_column(Text, default=None)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "platform": self.platform,
            "content_type": self.content_type,
            "title": self.title,
            "body": self.body,
            "media_paths": self.media_paths,
            "metadata": self.metadata_,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "published_at": (
                self.published_at.isoformat() if self.published_at else None
            ),
            "published_url": self.published_url,
        }
