"""Router de gestión de eventos/galas: entradas, asientos, reservas y asistentes."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user
from app.schemas.event import (
    EventTicketTypeCreate,
    EventTicketTypeUpdate,
    EventTicketTypeResponse,
    EventTicketTypePage,
    EventSeatBulkCreate,
    EventSeatUpdate,
    EventSeatResponse,
    EventSeatPage,
)
from app.services.event_service import (
    EventService,
    EventTicketTypeService,
    EventSeatService,
    EventReservationService,
    EventAttendeeService,
)
from app.services.award_service import AwardService
from app.services.festival_service import FestivalService
from app.services.user_alias_service import UserAliasService
from app.services.role_service import UserRoleService
from app.services.participant_tag_service import UserParticipantTagService
from app.routers.permissions import require_festival_admin
from app.routers.dependencies import get_or_404
from app.models.event import (
    Event,
    EventSeat,
    EventTicketType,
)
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
# Tipos de entrada
# ===========================


@router.get("/events/{event_id}/ticket-types/", response_model=EventTicketTypePage)
def list_ticket_types(
    event_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    get_or_404(db, Event, event_id, "Event")
    return ticket_type_service.get_by_event_paginated(db, event_id, page, size)


@router.post("/events/{event_id}/ticket-types/", response_model=EventTicketTypeResponse, status_code=201)
def create_ticket_type(
    event_id: int,
    tt: EventTicketTypeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    event = get_or_404(db, Event, event_id, "Event")
    require_festival_admin(db, current_user, event.festival_id)
    return ticket_type_service.create(db, tt, event_id=event_id)


@router.put("/ticket-types/{tt_id}", response_model=EventTicketTypeResponse)
def update_ticket_type(
    tt_id: int,
    tt: EventTicketTypeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, EventTicketType, tt_id, "Ticket type")
    event = get_or_404(db, Event, existing.event_id, "Event")
    require_festival_admin(db, current_user, event.festival_id)
    updated = ticket_type_service.update(db, tt_id, tt)
    if not updated:
        raise HTTPException(status_code=404, detail="Tipo de entrada no encontrado")
    return updated


@router.delete("/ticket-types/{tt_id}")
def delete_ticket_type(
    tt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, EventTicketType, tt_id, "Ticket type")
    event = get_or_404(db, Event, existing.event_id, "Event")
    require_festival_admin(db, current_user, event.festival_id)
    result = ticket_type_service.delete(db, tt_id)
    if not result:
        raise HTTPException(status_code=404, detail="Tipo de entrada no encontrado")
    return {"message": "Ticket type deleted"}


# ===========================
# Asientos
# ===========================


@router.get("/events/{event_id}/seats/", response_model=EventSeatPage)
def list_seats(
    event_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    section: str | None = None,
    db: Session = Depends(get_db),
):
    get_or_404(db, Event, event_id, "Event")
    return seat_service.get_by_event_paginated(db, event_id, page, size, section)


@router.post("/events/{event_id}/seats/bulk", response_model=list[EventSeatResponse], status_code=201)
def bulk_create_seats(
    event_id: int,
    bulk: EventSeatBulkCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    event = get_or_404(db, Event, event_id, "Event")
    require_festival_admin(db, current_user, event.festival_id)
    return seat_service.bulk_create(db, event_id, bulk)


@router.get("/events/{event_id}/seats/sections", response_model=list[str])
def list_seat_sections(event_id: int, db: Session = Depends(get_db)):
    get_or_404(db, Event, event_id, "Event")
    return seat_service.get_sections(db, event_id)


@router.get("/events/{event_id}/seats/counts", response_model=dict)
def get_seat_counts(event_id: int, db: Session = Depends(get_db)):
    get_or_404(db, Event, event_id, "Event")
    return seat_service.get_seat_counts(db, event_id)


@router.put("/seats/{seat_id}", response_model=EventSeatResponse)
def update_seat(
    seat_id: int,
    seat: EventSeatUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, EventSeat, seat_id, "Seat")
    event = get_or_404(db, Event, existing.event_id, "Event")
    require_festival_admin(db, current_user, event.festival_id)
    updated = seat_service.update(db, seat_id, seat)
    if not updated:
        raise HTTPException(status_code=404, detail="Asiento no encontrado")
    return updated


@router.post("/seats/{seat_id}/release")
def release_seat(
    seat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, EventSeat, seat_id, "Seat")
    event = get_or_404(db, Event, existing.event_id, "Event")
    require_festival_admin(db, current_user, event.festival_id)
    result = seat_service.release_seat(db, seat_id)
    if not result:
        raise HTTPException(status_code=404, detail="Asiento no encontrado")
    return {"message": "Seat released", "seat": result}


@router.delete("/seats/{seat_id}")
def delete_seat(
    seat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, EventSeat, seat_id, "Seat")
    event = get_or_404(db, Event, existing.event_id, "Event")
    require_festival_admin(db, current_user, event.festival_id)
    result = seat_service.delete(db, seat_id)
    if not result:
        raise HTTPException(status_code=404, detail="Asiento no encontrado")
    return {"message": "Seat deleted"}
