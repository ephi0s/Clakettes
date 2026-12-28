"""Router de gestión de eventos/galas: entradas, asientos, reservas y asistentes."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.event import Room
from app.auth import get_current_user
from app.schemas.event import (
    EventCreate,
    EventUpdate,
    EventResponse,
    EventPage,
    ScreeningItem,
    EventScreeningsResponse,
    ScreeningStatusUpdate,
    ScreeningNotesUpdate,
)
from app.enums import ScreeningStatus
from app.services.event_service import (
    EventService,
    EventTicketTypeService,
    EventSeatService,
    EventReservationService,
    EventAttendeeService,
)
from app.services.award_service import AwardService
from app.services.festival_service import FestivalService
from app.services.jury_vote_service import JuryVoteService
from app.services.user_alias_service import UserAliasService
from app.services.role_service import UserRoleService
from app.services.participant_tag_service import UserParticipantTagService
from app.services.export_service import (
    export_events_ics,
    load_festival_for_export,
)
from app.routers.permissions import require_festival_admin
from app.routers.dependencies import get_current_user_optional, get_or_404
from app.models.event import (
    Event,
    EventVisibilityScope,
)
from app.models.event_screening import EventScreening
from app.models.festival import Festival
from app.models.user import User

router = APIRouter()
event_service = EventService()
ticket_type_service = EventTicketTypeService()
seat_service = EventSeatService()
reservation_service = EventReservationService()
attendee_service = EventAttendeeService()
festival_service = FestivalService()
alias_service = UserAliasService()
user_role_service = UserRoleService()
user_participant_tag_service = UserParticipantTagService()
award_service = AwardService()

# ===========================
# Events
# ===========================


def _to_naive_utc(value: datetime | None) -> datetime | None:
    """Convierte un datetime con zona horaria a UTC naive para coincidir con el formato almacenado."""
    if value is None:
        return None
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


_VALID_VISIBILITY_SCOPES = {scope.value for scope in EventVisibilityScope}


def _validate_visibility_scope(value: str | None) -> str | None:
    """Rechaza ámbitos de visibilidad desconocidos pronto con un 422 claro."""
    if value is None:
        return None
    if value not in _VALID_VISIBILITY_SCOPES:
        raise HTTPException(
            status_code=422,
            detail=f"visibility_scope '{value}' no válido. Valores esperados: {sorted(_VALID_VISIBILITY_SCOPES)}",
        )
    return value


@router.get("/festivals/{festival_id}/events/", response_model=EventPage)
def list_events(
    festival_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    is_active: bool | None = None,
    is_public: bool | None = None,
    event_type: str | None = None,
    start_date_from: datetime | None = None,
    start_date_to: datetime | None = None,
    db: Session = Depends(get_db),
):
    get_or_404(db, Festival, festival_id, "Festival")
    return event_service.get_by_festival_paginated(
        db,
        festival_id,
        page,
        size,
        is_active,
        is_public,
        event_type,
        _to_naive_utc(start_date_from),
        _to_naive_utc(start_date_to),
    )


@router.get("/festivals/{festival_id}/events/export/ics")
def export_festival_events_ics(
    festival_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    festival = load_festival_for_export(db, festival_id)
    if festival is None:
        raise HTTPException(status_code=404, detail="Festival no encontrado")
    require_festival_admin(db, current_user, festival_id)
    ics_content = export_events_ics(festival)
    return StreamingResponse(
        iter([ics_content.encode("utf-8")]),
        media_type="text/calendar",
        headers={"Content-Disposition": "attachment; filename=calendar.ics"},
    )


@router.post("/festivals/{festival_id}/events/", response_model=EventResponse, status_code=201)
def create_event(
    festival_id: int,
    event: EventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Festival, festival_id, "Festival")
    require_festival_admin(db, current_user, festival_id)
    _validate_visibility_scope(event.visibility_scope)
    room = get_or_404(db, Room, event.room_id, "Room") if event.room_id is not None else None
    conflict = event_service.find_conflict(
        db,
        festival_id,
        event.venue,
        _to_naive_utc(event.start_date),
        _to_naive_utc(event.end_date),
        room_id=event.room_id,
    )
    if conflict:
        place = room.name if room else event.venue
        raise HTTPException(
            status_code=409,
            detail=f"Conflicto de horario con el evento {conflict.id} en '{place}'",
        )
    created = event_service.create(db, event, festival_id=festival_id, created_by=current_user.id)
    return event_service.set_visible_roles(db, created, event.visible_role_ids)


@router.get("/events/{event_id}", response_model=EventResponse)
def get_event(event_id: int, db: Session = Depends(get_db)):
    event = get_or_404(db, Event, event_id, "Event")
    return event


@router.put("/events/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    event: EventUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, Event, event_id, "Event")
    require_festival_admin(db, current_user, existing.festival_id)
    _validate_visibility_scope(event.visibility_scope)
    new_start = _to_naive_utc(event.start_date) if event.start_date is not None else existing.start_date
    new_end = _to_naive_utc(event.end_date) if event.end_date is not None else existing.end_date
    new_venue = event.venue if event.venue is not None else existing.venue
    new_room_id = event.room_id if event.room_id is not None else existing.room_id
    room = get_or_404(db, Room, new_room_id, "Room") if new_room_id is not None else None
    conflict = event_service.find_conflict(
        db,
        existing.festival_id,
        new_venue,
        new_start,
        new_end,
        exclude_event_id=event_id,
        room_id=new_room_id,
    )
    if conflict:
        place = room.name if room else new_venue
        raise HTTPException(
            status_code=409,
            detail=f"Conflicto de horario con el evento {conflict.id} en '{place}'",
        )
    updated = event_service.update(db, event_id, event)
    if not updated:
        raise HTTPException(status_code=404, detail="Evento no encontrado")
    return updated


@router.delete("/events/{event_id}")
def delete_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, Event, event_id, "Event")
    require_festival_admin(db, current_user, existing.festival_id)
    result = event_service.delete(db, event_id)
    if not result:
        raise HTTPException(status_code=404, detail="Evento no encontrado")
    return {"message": "Event deleted"}


@router.get("/festivals/{festival_id}/events/programacion", response_model=EventPage)
def get_programacion(
    festival_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=100),
    venue: str | None = None,
    start_date_from: datetime | None = None,
    start_date_to: datetime | None = None,
    db: Session = Depends(get_db),
):
    get_or_404(db, Festival, festival_id, "Festival")
    return event_service.get_by_festival_paginated(
        db,
        festival_id,
        page,
        size,
        True,
        None,
        "screening",
        _to_naive_utc(start_date_from),
        _to_naive_utc(start_date_to),
        venue,
    )


@router.get("/festivals/{festival_id}/events/check-conflict")
def check_conflict(
    festival_id: int,
    venue: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    exclude_event_id: int | None = None,
    room_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_festival_admin(db, current_user, festival_id)
    if room_id is not None:
        get_or_404(db, Room, room_id, "Room")
    conflict = event_service.find_conflict(
        db,
        festival_id,
        venue,
        _to_naive_utc(start_date) if start_date is not None else None,
        _to_naive_utc(end_date),
        exclude_event_id,
        room_id=room_id,
    )
    return {"conflict": conflict.id if conflict else None, "venue": venue, "room_id": room_id}


def _can_view_screening_details(db: Session, user: User | None, festival_id: int) -> bool:
    return user is not None and JuryVoteService().is_jury_or_above(db, user.id, festival_id)


@router.get("/events/{event_id}/screenings", response_model=EventScreeningsResponse)
def list_screenings(
    event_id: int,
    status: ScreeningStatus | None = None,
    include_disqualified: bool = True,
    participant_tag_id: int | None = None,
    participant_tag_category: str | None = None,
    participant_tag_verified_only: bool = False,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    event = get_or_404(db, Event, event_id, "Event")
    can_view_details = _can_view_screening_details(db, current_user, event.festival_id)
    all_rows = event_service.get_screenings(db, event_id)
    rows = all_rows
    if status:
        rows = [r for r in rows if r.status == status.value]
    if not include_disqualified:
        rows = [r for r in rows if r.status != ScreeningStatus.DISQUALIFIED.value]
    if participant_tag_id or participant_tag_category:
        from app.models.participant_tag import ParticipantTag
        from app.models.user_role import UserParticipantTag
        from app.enums import TagVerificationStatus

        author_ids = {r.shortfilm.user_id for r in rows if r.shortfilm}
        query = db.query(UserParticipantTag).filter(UserParticipantTag.user_id.in_(author_ids))
        if participant_tag_id:
            query = query.filter(UserParticipantTag.tag_id == participant_tag_id)
        if participant_tag_category:
            query = query.join(ParticipantTag, ParticipantTag.id == UserParticipantTag.tag_id).filter(
                ParticipantTag.category == participant_tag_category
            )
        if participant_tag_verified_only:
            query = query.filter(UserParticipantTag.verification_status == TagVerificationStatus.VERIFIED.value)
        tagged_author_ids = {ut.user_id for ut in query.all()}
        rows = [r for r in rows if r.shortfilm and r.shortfilm.user_id in tagged_author_ids]
    items = [
        ScreeningItem(
            shortfilm_id=r.shortfilm_id,
            sort_order=r.sort_order or 0,
            title=r.shortfilm.title if r.shortfilm else None,
            duration=r.shortfilm.duration if r.shortfilm else None,
            status=r.status or ScreeningStatus.PENDING.value,
            status_reason=r.status_reason if can_view_details else None,
            is_disqualified=r.is_disqualified,
            jury_notes=r.jury_notes if can_view_details else None,
            minutes=r.minutes,
            annotation=r.annotation if can_view_details else None,
            annotated_by=r.annotated_by if can_view_details else None,
            annotated_at=r.annotated_at if can_view_details else None,
        )
        for r in rows
    ]
    counts: dict[str, int] = {s.value: 0 for s in ScreeningStatus}
    for row in all_rows:
        key = row.status or ScreeningStatus.PENDING.value
        counts[key] = counts.get(key, 0) + 1
    paged_items = items[(page - 1) * size : page * size]
    return EventScreeningsResponse(
        event_id=event_id,
        shortfilm_ids=[i.shortfilm_id for i in paged_items],
        items=paged_items,
        total_duration=sum(i.duration for i in items if i.duration),
        counts_by_status=counts,
    )


@router.patch("/events/{event_id}/screenings/{shortfilm_id}")
def set_screening_status(
    event_id: int,
    shortfilm_id: int,
    body: ScreeningStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    event = get_or_404(db, Event, event_id, "Event")
    require_festival_admin(db, current_user, event.festival_id)
    row = event_service.set_screening_status(db, event_id, shortfilm_id, body.status.value, body.status_reason)
    if not row:
        raise HTTPException(status_code=404, detail="Proyección no encontrada")
    return {
        "event_id": event_id,
        "shortfilm_id": shortfilm_id,
        "status": row.status,
        "status_reason": row.status_reason,
        "is_disqualified": row.is_disqualified,
    }


@router.put("/events/{event_id}/screenings/{shortfilm_id}/notes")
def set_screening_notes(
    event_id: int,
    shortfilm_id: int,
    body: ScreeningNotesUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    event = get_or_404(db, Event, event_id, "Event")
    require_festival_admin(db, current_user, event.festival_id)
    row = event_service.set_screening_notes(
        db,
        event_id,
        shortfilm_id,
        body.jury_notes,
        body.minutes,
        body.annotation.value if body.annotation else None,
        current_user.id,
    )
    if not row:
        raise HTTPException(status_code=404, detail="Proyección no encontrada")
    return {
        "event_id": event_id,
        "shortfilm_id": shortfilm_id,
        "jury_notes": row.jury_notes,
        "minutes": row.minutes,
        "annotation": row.annotation,
        "annotated_by": row.annotated_by,
        "annotated_at": row.annotated_at,
    }


@router.put("/events/{event_id}/screenings")
def set_screenings(
    event_id: int,
    body: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    event = get_or_404(db, Event, event_id, "Event")
    require_festival_admin(db, current_user, event.festival_id)
    ids = body.get("shortfilm_ids", [])
    updated = event_service.set_screenings(db, event, [int(i) for i in ids])
    return {"event_id": event_id, "shortfilm_ids": updated.screening_shortfilm_ids}


@router.get("/festivals/{festival_id}/screenings")
def festival_screenings(
    festival_id: int,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    """Estado de cribado de todas las obras de un festival, agregado por evento.

    Devuelve, por cada cortometraje que tenga al menos un screening en un evento
    del festival, su último estado conocido (priorizando 'disqualified' si
    existe) para que el jurado sepa qué obras son elegibles para votar.
    """
    get_or_404(db, Festival, festival_id, "Festival")
    can_view_details = _can_view_screening_details(db, current_user, festival_id)
    events = db.query(Event).filter(Event.festival_id == festival_id).all()
    event_ids = [e.id for e in events]
    result = {}
    if event_ids:
        rows = db.query(EventScreening).filter(EventScreening.event_id.in_(event_ids)).all()
        # Un cortometraje puede tener screenings en varios eventos; conserva el
        # estado más restrictivo (disqualified > screened > pending).
        rank = {"disqualified": 3, "screened": 2, "pending": 1}
        for row in rows:
            sid = row.shortfilm_id
            status = row.status or "pending"
            prev = result.get(sid)
            if prev is None or rank.get(status, 0) > rank.get(prev["status"], 0):
                result[sid] = {
                    "shortfilm_id": sid,
                    "event_id": row.event_id,
                    "status": status,
                    "status_reason": row.status_reason if can_view_details else None,
                    "is_disqualified": row.is_disqualified,
                    "jury_notes": row.jury_notes if can_view_details else None,
                    "annotation": row.annotation if can_view_details else None,
                }
    return {"festival_id": festival_id, "screenings": list(result.values())}


@router.get("/events/{event_id}/occupancy")
def get_occupancy(event_id: int, db: Session = Depends(get_db)):
    event = get_or_404(db, Event, event_id, "Event")
    return {"event_id": event_id, **event_service.occupancy(db, event)}
