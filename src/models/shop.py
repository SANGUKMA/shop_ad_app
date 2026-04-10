import uuid

from sqlalchemy import JSON, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base


class ShopInfo(Base):
    __tablename__ = "shop_info"

    id: Mapped[str] = mapped_column(
        primary_key=True, default=lambda: str(uuid.uuid4())
    )
    name: Mapped[str] = mapped_column(default="")
    address: Mapped[str] = mapped_column(Text, default="")
    phone: Mapped[str] = mapped_column(default="")
    description: Mapped[str] = mapped_column(Text, default="")
    services: Mapped[dict | None] = mapped_column(JSON, default=None)
    photos: Mapped[dict | None] = mapped_column(JSON, default=None)
    tone_config: Mapped[dict | None] = mapped_column(JSON, default=None)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "address": self.address,
            "phone": self.phone,
            "description": self.description,
            "services": self.services,
            "photos": self.photos,
            "tone_config": self.tone_config,
        }
