"""Modelo base abstracto con los campos id, created_at y updated_at."""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, DateTime
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class BaseModel(Base):
    """Base abstracta para todos los modelos de dominio.

    Toda tabla que herede de esta incluye:
        id: Clave primaria entera autoincremental.
        created_at: Marca de tiempo fijada al crear.
        updated_at: Marca de tiempo actualizada en cada modificación.
    """

    __abstract__ = True
    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)
    )
