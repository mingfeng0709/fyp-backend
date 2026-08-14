from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class ChatRoom(Base):
    __tablename__ = "chatrooms"
    __table_args__ = (
        UniqueConstraint("user1_id", "user2_id", name="uq_chatroom_users"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user1_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    user2_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    messages = relationship("Message", back_populates="chatroom", cascade="all, delete-orphan")
