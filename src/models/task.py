import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base

TASK_STATUSES = ("pending", "running", "success", "failed")


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[str] = mapped_column(
        primary_key=True, default=lambda: str(uuid.uuid4())
    )
    content_id: Mapped[str | None] = mapped_column(
        ForeignKey("contents.id"), default=None
    )
    agent: Mapped[str] = mapped_column()  # orchestrator, content, media, review, publisher
    action: Mapped[str] = mapped_column()  # generate_text, generate_image, review, publish
    status: Mapped[str] = mapped_column(
        Enum(*TASK_STATUSES, name="task_status_enum"), default="pending"
    )
    error_message: Mapped[str | None] = mapped_column(Text, default=None)
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "content_id": self.content_id,
            "agent": self.agent,
            "action": self.action,
            "status": self.status,
            "error_message": self.error_message,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": (
                self.completed_at.isoformat() if self.completed_at else None
            ),
        }
