"""Modelo Message — mensajes de chat P2P y de grupo con contenido enriquecido."""

from sqlalchemy import Column, Integer, String, Text, Boolean, ForeignKey, Float
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Message(BaseModel):
    """Mensaje de chat entre usuarios, con soporte P2P y de grupo.

    Tipos de mensaje (``message_type``):
        - ``text``: contenido de texto plano
        - ``image``: imagen enviada vía media_url
        - ``location``: coordenadas geográficas (latitude / longitude)
        - ``vcard``: datos de tarjeta de contacto (JSON en vcard_data)
        - ``ical``: datos de evento de calendario (JSON en ical_data)

    Relaciones:
        sender: Usuario que envió el mensaje.
        receiver: Destinatario P2P (None en mensajes de grupo).
    """

    __tablename__ = "messages"

    content = Column(Text, nullable=False)
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    receiver_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    group_id = Column(Integer, nullable=True, index=True)
    channel_id = Column(Integer, ForeignKey("channels.id"), nullable=True, index=True)
    is_read = Column(Boolean, default=False)

    # Campos de contenido enriquecido
    message_type = Column(String(20), nullable=False, default="text")
    media_url = Column(Text, nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    vcard_data = Column(Text, nullable=True)
    ical_data = Column(Text, nullable=True)

    sender = relationship("User", foreign_keys=[sender_id])
    receiver = relationship("User", foreign_keys=[receiver_id])
    channel = relationship("Channel", foreign_keys=[channel_id])
