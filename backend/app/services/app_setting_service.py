"""Servicio de AppSetting: ajustes en tiempo de ejecución activados por un admin global.

SQLite almacena un escalar JSON como texto, así que ``true`` vuelve como la cadena
``"true"``. Cada lectura pasa por :func:`coerce` para normalizar el valor según el
``value_type`` de la fila antes de entregarlo a quien llama.
"""

from typing import Any

from sqlalchemy.orm import Session

from app.models.app_setting import AppSetting

#: Claves de ajustes conocidas.
CALENDAR_ENABLED = "calendar.enabled"
BADGES_ENABLED = "badges.enabled"

#: Valores por defecto cuando una clave aún no tiene fila.
DEFAULTS: dict[str, Any] = {
    CALENDAR_ENABLED: True,
    BADGES_ENABLED: False,
}


def coerce(value: Any, value_type: str) -> Any:
    """Normaliza *value* leído de la base de datos al *value_type* indicado.

    SQLite devuelve escalares JSON como cadenas (``"true"``, ``"3"``), MariaDB los
    devuelve ya tipados, así que aquí se cubren ambas rutas.
    """
    if value_type == "boolean":
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in ("true", "1", "yes", "on")
        return bool(value)
    if value_type == "integer":
        try:
            return int(value)
        except (TypeError, ValueError):
            return None
    if value_type == "string":
        return None if value is None else str(value)
    return value


class AppSettingService:
    """Lee y escribe filas en la tabla clave/valor ``app_settings``."""

    def get_row(self, db: Session, key: str) -> AppSetting | None:
        return db.query(AppSetting).filter(AppSetting.key == key).first()

    def get_value(self, db: Session, key: str, default: Any = None) -> Any:
        """Devuelve el valor coercionado de *key*, o *default* si no está definido."""
        row = self.get_row(db, key)
        if row is None:
            return DEFAULTS.get(key, default)
        value = coerce(row.value, row.value_type)
        if value is None:
            return DEFAULTS.get(key, default)
        return value

    def set_value(self, db: Session, key: str, value: Any, description: str | None = None) -> AppSetting:
        """Inserta o actualiza *key*, coaccionando *value* a su tipo declarado."""
        row = self.get_row(db, key)
        if row is None:
            row = AppSetting(key=key, value_type="boolean" if isinstance(value, bool) else "string")
            db.add(row)
        elif isinstance(value, bool):
            row.value_type = "boolean"
        row.value = value
        if description is not None:
            row.description = description
        db.commit()
        db.refresh(row)
        return row

    def is_calendar_enabled(self, db: Session) -> bool:
        """Devuelve True cuando el admin global tiene la agenda compartida habilitada."""
        return bool(self.get_value(db, CALENDAR_ENABLED, True))

    def is_badges_enabled(self, db: Session) -> bool:
        """Devuelve True cuando el equipo admin de la plataforma tiene las insignias habilitadas."""
        return bool(self.get_value(db, BADGES_ENABLED, False))
