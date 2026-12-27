"""Modelo Festival — información de un festival de cine."""

from sqlalchemy import Column, String, Text, Float, Boolean, JSON
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Festival(BaseModel):
    """Festival de cine con geolocalización, web y estado activo.

    Relaciones:
        shortfilms: Cortometrajes enviados a este festival.
        users: Usuarios asociados mediante la tabla many-to-many ``user_festival``.
        festival_roles: Configuraciones de roles específicas del festival.
        festival_participant_tags: Configuraciones de etiquetas de participante del festival.
        user_roles: Asignaciones de rol de usuario acotadas a este festival.
        user_participant_tags: Asignaciones de etiqueta de usuario acotadas a este festival.
    """

    __tablename__ = "festivals"

    name = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=True, index=True)
    location = Column(String(200), nullable=True, index=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    is_active = Column(Boolean, default=True)
    website = Column(String(500), nullable=True)
    logo_url = Column(String(500), nullable=True)
    banner_url = Column(String(500), nullable=True)
    tagline = Column(String(200), nullable=True)
    social_links = Column(JSON, nullable=True)
    allow_alias_display = Column(Boolean, default=False)  # El usuario puede mostrar alias en lugar del nombre real
    show_in_calendar = Column(Boolean, default=True)  # La administración global controla la inclusión en la agenda
    images = Column(JSON, nullable=True)  # Lista de URLs de imágenes

    shortfilms = relationship("ShortFilm", back_populates="festival")
    users = relationship("User", secondary="user_festival", back_populates="festivals")
    festival_roles = relationship("FestivalRole", back_populates="festival", cascade="all, delete-orphan")
    festival_participant_tags = relationship(
        "FestivalParticipantTag", back_populates="festival", cascade="all, delete-orphan"
    )
    user_roles = relationship("UserRole", back_populates="festival", cascade="all, delete-orphan")
    user_participant_tags = relationship("UserParticipantTag", back_populates="festival", cascade="all, delete-orphan")
    registration_forms = relationship("RegistrationForm", back_populates="festival", cascade="all, delete-orphan")
    registrations = relationship(
        "FestivalRegistration",
        foreign_keys="FestivalRegistration.festival_id",
        back_populates="festival",
        cascade="all, delete-orphan",
    )
    events = relationship("Event", back_populates="festival", cascade="all, delete-orphan")
    rulebooks = relationship("FestivalRulebook", back_populates="festival", cascade="all, delete-orphan")
    awards = relationship("Award", back_populates="festival", cascade="all, delete-orphan")
    festival_locations = relationship("FestivalLocation", back_populates="festival", cascade="all, delete-orphan")
