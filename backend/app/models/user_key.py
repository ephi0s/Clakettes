"""Modelo para almacenar claves públicas E2EE por usuario."""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class UserKey(BaseModel):
    """Almacena la clave pública X25519 de un usuario para cifrado de extremo a extremo.

    Cada usuario puede tener un par de claves activo. La clave privada nunca sale
    del dispositivo cliente; aquí solo se sube la pública para que otros usuarios
    puedan derivar secretos compartidos.
    """

    __tablename__ = "user_keys"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True, index=True)
    public_key_x25519 = Column(Text, nullable=False)  # Clave pública de 32 bytes en base64
    key_identifier = Column(String(64), nullable=False, unique=True)  # Huella SHA-256
    is_active = Column(Integer, default=1)  # Booleano en SQLite
    rotated_at = Column(DateTime, nullable=True)

    user = relationship("User", foreign_keys=[user_id])

    @property
    def is_active_bool(self) -> bool:
        return bool(self.is_active)
