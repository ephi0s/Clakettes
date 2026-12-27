"""Modelo FestivalRulebook — bases de un festival (sección oficial, certámenes, actividades)."""

from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from app.enums import FestivalRulebookCategory
from app.models.base import BaseModel


class FestivalRulebook(BaseModel):
    """Bases publicadas por un festival.

    Cada documento pertenece a un festival y, opcionalmente, a uno de sus
    eventos (certamen o actividad). El documento se ofrece como archivo subido
    (normalmente PDF, en ``file_url``) o como URL externa (``external_url``).
    Debe existir al menos uno de los dos, aunque pueden coexistir (espejo externo
    del archivo subido).
    """

    __tablename__ = "festival_rulebooks"

    festival_id = Column(Integer, ForeignKey("festivals.id"), nullable=False, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(50), nullable=False, default=FestivalRulebookCategory.OFFICIAL_SECTION.value)
    file_url = Column(String(500), nullable=True)
    external_url = Column(String(500), nullable=True)
    is_published = Column(Boolean, default=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    festival = relationship("Festival", back_populates="rulebooks")
    event = relationship("Event", back_populates="rulebooks")
    creator = relationship("User", foreign_keys=[created_by])
    updater = relationship("User", foreign_keys=[updated_by])
