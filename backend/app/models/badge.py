"""Modelos de insignias de mérito para perfiles de usuario y festival."""

from sqlalchemy import Boolean, Column, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Badge(BaseModel):
    """Definición de insignia creada por el equipo de administración.

    ``scope`` es ``platform`` (concedida por la administración central) o
    ``festival`` (concedida por el festival indicado en ``festival_id``, p. ej.
    veterano, miembro popular, rol de organización o premio especial).
    ``conditions`` guarda un descriptor JSON como
    ``{"type": "veteran", "min_festivals": 3}`` que se evalúa al asignar salvo
    que ``require_conditions`` sea False. ``image_url`` apunta a la imagen de la
    insignia (se prefiere SVG).
    """

    __tablename__ = "badges"

    name = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    image_url = Column(String(500), nullable=True)
    scope = Column(String(20), default="platform")
    category = Column(String(30), nullable=True)
    festival_id = Column(Integer, ForeignKey("festivals.id"), nullable=True, index=True)
    conditions = Column(JSON, nullable=True)
    require_conditions = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    festival = relationship("Festival")
    assignments = relationship("BadgeAssignment", back_populates="badge", cascade="all, delete-orphan")


class BadgeAssignment(BaseModel):
    """Insignia concedida a un perfil de usuario o de festival."""

    __tablename__ = "badge_assignments"

    badge_id = Column(Integer, ForeignKey("badges.id"), nullable=False, index=True)
    target_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    target_festival_id = Column(Integer, ForeignKey("festivals.id"), nullable=True, index=True)
    granted_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    grant_festival_id = Column(Integer, ForeignKey("festivals.id"), nullable=True)
    reason = Column(Text, nullable=True)

    badge = relationship("Badge", back_populates="assignments")
