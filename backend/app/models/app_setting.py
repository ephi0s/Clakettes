"""Almacén clave/valor para ajustes de ejecución gestionados desde el panel admin.

Los ajustes se guardan en la base de datos (no en el entorno) para que una
persona admin global pueda cambiarlos en caliente por la API. Las claves
conocidas se listan en ``app.services.app_setting_service``.
"""

from sqlalchemy import Column, String, JSON
from app.models.base import BaseModel


class AppSetting(BaseModel):
    """Un ajuste de ejecución.

    Atributos:
        key: Identificador único con puntos, p. ej. ``calendar.enabled``.
        value: Valor serializable en JSON (bool, str, int, list...).
        value_type: Tipo declarado usado para convertir el valor al leerlo.
        description: Explicación legible que se muestra en el panel admin.
    """

    __tablename__ = "app_settings"

    key = Column(String(100), nullable=False, unique=True, index=True)
    value = Column(JSON, nullable=True)
    value_type = Column(String(20), nullable=False, default="boolean")
    description = Column(String(300), nullable=True)

    def __repr__(self):
        return f"<AppSetting(key='{self.key}', value={self.value!r})>"
