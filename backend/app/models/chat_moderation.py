"""Modelos SQLAlchemy para la moderación del chat y la cola duradera de mensajes."""

from datetime import datetime, timezone

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint

from app.models.base import Base, BaseModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class MessageReport(BaseModel):
    __tablename__ = "message_reports"

    reporter_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=False, index=True)
    reason = Column(String(500), nullable=False)
    status = Column(String(20), nullable=False, default="pending", index=True)


class ChatMute(BaseModel):
    __tablename__ = "chat_mutes"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    channel_id = Column(Integer, ForeignKey("channels.id"), nullable=True, index=True)
    node_domain = Column(String(255), nullable=True, index=True)
    until = Column(DateTime, nullable=False)
    reason = Column(String(500), nullable=True)


class ChatOutbox(Base):
    __tablename__ = "chat_outbox"
    __table_args__ = (UniqueConstraint("message_id", name="uq_chat_outbox_message_id"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    message_id = Column(String(36), nullable=False, index=True)
    node_origin = Column(String(255), nullable=False, index=True)
    subject = Column(String(255), nullable=False, index=True)
    payload = Column(JSON, nullable=False)
    signature = Column(Text, nullable=True)
    status = Column(String(16), nullable=False, default="pending", index=True)
    attempts = Column(Integer, nullable=False, default=0)
    last_error = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow, index=True)
