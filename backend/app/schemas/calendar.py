"""Esquemas de la agenda compartida entre festivales y su configuración de visibilidad."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AgendaEventResponse(BaseModel):
    """Evento de la agenda compartida, enriquecido con su festival.

    ``is_private`` indica al cliente que el evento solo es visible para un
    público restringido, para poder mostrarlo con estilo distinto. Los eventos
    restringidos solo se devuelven a usuarios que pasan la comprobación de visibilidad.
    """

    id: int
    festival_id: int
    festival_name: str
    title: str
    description: str | None = None
    short_description: str | None = None
    event_type: str = "other"
    start_date: datetime
    end_date: datetime | None = None
    location: str | None = None
    venue: str | None = None
    venue_latitude: float | None = None
    venue_longitude: float | None = None
    image_url: str | None = None
    color: str | None = None
    capacity: int | None = None
    is_active: bool = True
    visibility_scope: str = "public"
    is_private: bool = False
    updated_at: datetime | None = None


class AgendaResponse(BaseModel):
    """Carga útil de la agenda consumida por el panel y la pantalla de calendario."""

    enabled: bool = True
    festivals: list["AgendaFestivalResponse"] = []
    events: list[AgendaEventResponse] = []
    total: int = 0

    model_config = ConfigDict(from_attributes=True)


class AgendaFestivalResponse(BaseModel):
    """Festival que aporta eventos a la agenda."""

    id: int
    name: str
    logo_url: str | None = None
    location: str | None = None
    event_count: int = 0


AgendaResponse.model_rebuild()


class CalendarFestivalVisibility(BaseModel):
    """Indicador de inclusión por festival mostrado en la pantalla de ajustes de admin."""

    id: int
    name: str
    logo_url: str | None = None
    location: str | None = None
    is_active: bool = True
    show_in_calendar: bool = True
    event_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class CalendarSettingsResponse(BaseModel):
    """Configuración completa del calendario. Solo administración."""

    calendar_enabled: bool = True
    festivals: list[CalendarFestivalVisibility] = []


class CalendarSettingsPublic(BaseModel):
    """Carga mínima para visitantes anónimos: solo si se muestra la agenda."""

    calendar_enabled: bool = True


class CalendarSettingsUpdate(BaseModel):
    """Carga de admin para activar/desactivar la agenda y la inclusión por festival.

    Los campos omitidos no se modifican.
    """

    calendar_enabled: bool | None = None
    festival_ids: list[int] | None = Field(
        None,
        description="Festivals to include in the agenda. Defaults to all when omitted.",
    )


class DavCollectionResponse(BaseModel):
    """Colección CalDAV a la que puede suscribirse la persona autenticada."""

    name: str
    display_name: str
    description: str | None = None


class DavTokenResponse(BaseModel):
    """Emitido al crear el token. `token` se devuelve una sola vez."""

    token: str
    expires_at: datetime | None = None
    collections: list[DavCollectionResponse] = []


class DavTokenStatusResponse(BaseModel):
    """Nunca contiene el token en sí."""

    has_token: bool
    expires_at: datetime | None = None
    collections: list[DavCollectionResponse] = []
