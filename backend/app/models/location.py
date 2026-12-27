"""Modelo Location — lugares geográficos con nombre, metadatos, imágenes y asociaciones a películas."""

from sqlalchemy import Column, String, Text, Float, Boolean, JSON, Integer, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Location(BaseModel):
    """Lugar geográfico con nombre que puede usarse como localización de rodaje.

    Relaciones:
        added_by_user: Usuario que creó la localización.
        location_tags: Etiquetas moderables propuestas por usuarios.
        film_locations: Cortometrajes rodados en esta localización.
        location_images: Imágenes de galería (subidas o enlazadas).
        related_from / related_to: Vínculos con otras localizaciones.
    """

    __tablename__ = "locations"

    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    address = Column(String(300), nullable=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    tags = Column(JSON, nullable=True)
    images = Column(JSON, nullable=True)
    is_active = Column(Boolean, default=True)
    added_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    badge = Column(String(20), nullable=True)

    added_by_user = relationship("User", foreign_keys=[added_by], back_populates="added_locations")
    location_tags = relationship("LocationTag", back_populates="location", cascade="all, delete-orphan")
    film_locations = relationship("ShortFilmLocation", back_populates="location", cascade="all, delete-orphan")
    location_images = relationship("LocationImage", back_populates="location", cascade="all, delete-orphan")
    related_from = relationship(
        "LocationRelation",
        foreign_keys="LocationRelation.location_id",
        back_populates="location",
        cascade="all, delete-orphan",
    )
    related_to = relationship(
        "LocationRelation",
        foreign_keys="LocationRelation.related_location_id",
        back_populates="related_location",
        cascade="all, delete-orphan",
    )
    festival_locations = relationship("FestivalLocation", back_populates="location", cascade="all, delete-orphan")
