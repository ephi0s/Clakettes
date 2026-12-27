"""Router de la agenda compartida: un calendario que abarca todos los festivales visibles.

``GET /api/calendar/agenda`` es público a propósito: las visitas ven eventos
públicos y quienes están autenticados también ven los eventos dirigidos a ellos.
"""

from datetime import datetime

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user
from app.dav import auth as dav_auth
from app.models.user import User
from app.routers.dependencies import get_current_user_optional
from app.routers.permissions import require_admin
from app.http_utils import client_ip
from app.schemas.calendar import (
    AgendaResponse,
    CalendarSettingsPublic,
    CalendarSettingsResponse,
    CalendarSettingsUpdate,
    DavCollectionResponse,
    DavTokenResponse,
    DavTokenStatusResponse,
)
from app.services.app_setting_service import AppSettingService
from app.services.calendar_service import CalendarService
from app.services.dav_service import DavService

router = APIRouter()
calendar_service = CalendarService()
setting_service = AppSettingService()
dav_service = DavService()


@router.get("/agenda", response_model=AgendaResponse)
def get_agenda(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    festival_ids: list[int] | None = Query(None),
    event_type: str | None = None,
    limit: int = Query(200, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    """Devuelve la agenda visible para quien llama en todos los festivales visibles."""
    return calendar_service.get_agenda(
        db,
        user=current_user,
        date_from=date_from,
        date_to=date_to,
        festival_ids=festival_ids,
        event_type=event_type,
        limit=limit,
    )


@router.get("/agenda/export/ics", response_class=PlainTextResponse)
def export_agenda_ics(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    festival_ids: list[int] | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    """Descarga la agenda como archivo ICS."""
    agenda = calendar_service.get_agenda(
        db,
        user=current_user,
        date_from=date_from,
        date_to=date_to,
        festival_ids=festival_ids,
        limit=1000,
    )
    return PlainTextResponse(
        calendar_service.export_ics(agenda),
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=agenda.ics"},
    )


@router.get("/settings", response_model=CalendarSettingsPublic)
def get_public_settings(db: Session = Depends(get_db)):
    """Flag público que indica al cliente si debe mostrar la agenda."""
    return CalendarSettingsPublic(calendar_enabled=setting_service.is_calendar_enabled(db))


@router.get("/admin/settings", response_model=CalendarSettingsResponse)
def get_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Configuración completa del calendario, incluida la inclusión por festival. Solo admin."""
    require_admin(current_user, db)
    return calendar_service.get_settings(db)


@router.put("/admin/settings", response_model=CalendarSettingsResponse)
def update_settings(
    body: CalendarSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Activa/desactiva la agenda y elige qué festivales aparecen. Solo admin."""
    require_admin(current_user, db)
    return calendar_service.update_settings(
        db,
        calendar_enabled=body.calendar_enabled,
        festival_ids=body.festival_ids,
    )


def _dav_collections(db: Session, user: User) -> list[DavCollectionResponse]:
    """Colecciones a las que el usuario puede suscribirse por CalDAV."""
    return [
        DavCollectionResponse(
            name=calendar.name,
            display_name=calendar.display_name,
            description=calendar.description,
        )
        for calendar in dav_service.list_calendars(db, user)
    ]


@router.post("/dav/token", response_model=DavTokenResponse)
def create_dav_token(request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Emite un token CalDAV y lo devuelve una sola vez. Generarlo rota el token anterior."""
    from app.services.audit_service import AuditService

    raw = dav_auth.generate_token()
    current_user.dav_token_hash = dav_auth.hash_token(raw)
    current_user.dav_token_expires_at = dav_auth.token_expiry()
    db.commit()
    AuditService().log(
        db,
        "dav.token.issue",
        actor_user_id=current_user.id,
        ip_address=client_ip(request),
    )
    return DavTokenResponse(
        token=raw, expires_at=current_user.dav_token_expires_at, collections=_dav_collections(db, current_user)
    )


@router.get("/dav/token", response_model=DavTokenStatusResponse)
def get_dav_token_status(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Indica si existe un token CalDAV. El token en sí nunca se devuelve."""
    active = not dav_auth.is_token_expired(current_user)
    return DavTokenStatusResponse(
        has_token=active,
        expires_at=current_user.dav_token_expires_at if active else None,
        collections=_dav_collections(db, current_user),
    )


@router.delete("/dav/token", response_model=DavTokenStatusResponse)
def revoke_dav_token(request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Revoca el token CalDAV y rompe de inmediato todas las suscripciones."""
    from app.services.audit_service import AuditService

    current_user.dav_token_hash = None
    current_user.dav_token_expires_at = None
    db.commit()
    AuditService().log(
        db,
        "dav.token.revoke",
        actor_user_id=current_user.id,
        ip_address=client_ip(request),
    )
    return DavTokenStatusResponse(has_token=False, collections=_dav_collections(db, current_user))
