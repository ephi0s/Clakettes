"""Modelos de canal y membresía para salas comunitarias y grupos privados."""

from sqlalchemy import Column, Integer, String, Text, Boolean, ForeignKey, DateTime, func, CheckConstraint
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Channel(BaseModel):
    """Canal de chat: comunidad pública o sala privada (máx. 20 miembros).

    Tipos:
        - community: abierto a los miembros del festival o de la plataforma.
        - private: salas solo por invitación, limitadas por ``max_members`` (20 por defecto).
    """

    __tablename__ = "channels"
    __table_args__ = (CheckConstraint("max_members IS NULL OR max_members > 0", name="ck_channel_max_members"),)

    name = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=True)
    channel_type = Column(String(20), nullable=False, default="community")  # community | private | broadcast
    max_members = Column(Integer, nullable=True, default=20)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    festival_id = Column(Integer, ForeignKey("festivals.id"), nullable=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=True, index=True)
    is_active = Column(Boolean, default=True)

    creator = relationship("User", foreign_keys=[created_by])
    members = relationship("ChannelMember", back_populates="channel", cascade="all, delete-orphan")


class ChannelMember(BaseModel):
    """Membresía y rol dentro de un canal."""

    __tablename__ = "channel_members"
    __table_args__ = (CheckConstraint("role IN ('admin', 'moderator', 'member')", name="ck_channel_member_role"),)

    channel_id = Column(Integer, ForeignKey("channels.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    role = Column(String(20), nullable=False, default="member")
    joined_at = Column(DateTime, default=func.now())
    is_active = Column(Boolean, default=True)

    channel = relationship("Channel", back_populates="members")
    user = relationship("User", foreign_keys=[user_id])
