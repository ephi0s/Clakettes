"""Router de gestión de eventos/galas: entradas, asientos, reservas y asistentes."""

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user
from app.schemas.event import (
    EventResponse,
    EventReservationCreate,
    EventReservationUpdate,
    EventReservationResponse,
    EventReservationPage,
    EventAttendeeCreate,
    EventAttendeeUpdate,
    EventAttendeeResponse,
    EventAttendeePage,
    EventTicketCodeResponse,
    EventCheckInRequest,
    EventCheckInResponse,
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
from app.services.export_service import (
    export_attendees_csv,
    load_event_for_attendee_export,
)
from app.routers.permissions import is_admin, require_festival_admin
from app.routers.dependencies import get_or_404
from app.models.event import (
    Event,
    EventAttendee,
    EventReservation,
    EventSeat,
    SeatStatus,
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
# Reservas
# ===========================


@router.get("/events/{event_id}/reservations/", response_model=EventReservationPage)
def list_reservations(
    event_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Event, event_id, "Event")
    return reservation_service.get_by_event_paginated(db, event_id, page, size, status)


@router.post("/events/{event_id}/reservations/", response_model=EventReservationResponse, status_code=201)
def create_reservation(
    event_id: int,
    reservation: EventReservationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Event, event_id, "Event")
    if reservation.event_id != event_id:
        raise HTTPException(status_code=400, detail="event_id no coincide con la URL")
    result = reservation_service.create_with_attendees(db, current_user.id, reservation)
    if not result:
        raise HTTPException(status_code=400, detail="No se pudo crear la reserva")
    return result


@router.put("/reservations/{reservation_id}", response_model=EventReservationResponse)
def update_reservation(
    reservation_id: int,
    reservation: EventReservationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, EventReservation, reservation_id, "Reservation")
    event = get_or_404(db, Event, existing.event_id, "Event")
    if existing.user_id != current_user.id and not is_admin(current_user):
        require_festival_admin(db, current_user, event.festival_id)
    updated = reservation_service.update(db, reservation_id, reservation)
    if not updated:
        raise HTTPException(status_code=404, detail="Reserva no encontrada")
    return updated


@router.post("/reservations/{reservation_id}/confirm")
def confirm_reservation(
    reservation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, EventReservation, reservation_id, "Reservation")
    event = get_or_404(db, Event, existing.event_id, "Event")
    if existing.user_id != current_user.id and not is_admin(current_user):
        require_festival_admin(db, current_user, event.festival_id)
    result = reservation_service.confirm(db, reservation_id)
    if not result:
        raise HTTPException(status_code=400, detail="No se pudo confirmar la reserva")
    return {"message": "Reservation confirmed", "reservation": result}


@router.post("/reservations/{reservation_id}/cancel")
def cancel_reservation(
    reservation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, EventReservation, reservation_id, "Reservation")
    event = get_or_404(db, Event, existing.event_id, "Event")
    if existing.user_id != current_user.id and not is_admin(current_user):
        require_festival_admin(db, current_user, event.festival_id)
    result = reservation_service.cancel(db, reservation_id)
    if not result:
        raise HTTPException(status_code=400, detail="No se pudo cancelar la reserva")
    return {"message": "Reservation cancelled", "reservation": result}


@router.delete("/reservations/{reservation_id}")
def delete_reservation(
    reservation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, EventReservation, reservation_id, "Reservation")
    event = get_or_404(db, Event, existing.event_id, "Event")
    if existing.user_id != current_user.id and not is_admin(current_user):
        require_festival_admin(db, current_user, event.festival_id)
    result = reservation_service.delete(db, reservation_id)
    if not result:
        raise HTTPException(status_code=404, detail="Reserva no encontrada")
    return {"message": "Reservation deleted"}


# ===========================
# Asistentes
# ===========================


@router.get("/events/{event_id}/attendees/", response_model=EventAttendeePage)
def list_attendees(
    event_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status: str | None = None,
    include_hidden: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    event = get_or_404(db, Event, event_id, "Event")
    require_festival_admin(db, current_user, event.festival_id)
    return attendee_service.get_by_event_paginated(db, event_id, page, size, status, include_hidden)


@router.post("/events/{event_id}/attendees/", response_model=EventAttendeeResponse, status_code=201)
def create_attendee(
    event_id: int,
    attendee: EventAttendeeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Event, event_id, "Event")
    if attendee.seat_id:
        seat = get_or_404(db, EventSeat, attendee.seat_id, "Seat")
        if seat.status != SeatStatus.AVAILABLE.value:
            raise HTTPException(status_code=400, detail="El asiento no está disponible")
    return attendee_service.create_with_seat(db, attendee, event_id, current_user.id)


@router.get("/attendees/{attendee_id}", response_model=EventAttendeeResponse)
def get_attendee(
    attendee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    attendee = get_or_404(db, EventAttendee, attendee_id, "Attendee")
    event = get_or_404(db, Event, attendee.event_id, "Event")
    if attendee.user_id != current_user.id:
        require_festival_admin(db, current_user, event.festival_id)
    return attendee


@router.put("/attendees/{attendee_id}", response_model=EventAttendeeResponse)
def update_attendee(
    attendee_id: int,
    attendee: EventAttendeeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, EventAttendee, attendee_id, "Attendee")
    event = get_or_404(db, Event, existing.event_id, "Event")
    if existing.user_id != current_user.id and not is_admin(current_user):
        require_festival_admin(db, current_user, event.festival_id)
    updated = attendee_service.update(db, attendee_id, attendee)
    if not updated:
        raise HTTPException(status_code=404, detail="Asistente no encontrado")
    return updated


@router.post("/attendees/{attendee_id}/check-in")
def check_in_attendee(
    attendee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, EventAttendee, attendee_id, "Attendee")
    event = get_or_404(db, Event, existing.event_id, "Event")
    if existing.user_id != current_user.id and not is_admin(current_user):
        require_festival_admin(db, current_user, event.festival_id)
    result = attendee_service.check_in(db, attendee_id)
    if not result:
        raise HTTPException(status_code=404, detail="Asistente no encontrado")
    return {"message": "Check-in successful", "attendee": result}


@router.get("/attendees/{attendee_id}/ticket", response_model=EventTicketCodeResponse)
def get_attendee_ticket(
    attendee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Devuelve el código opaco de entrada al propietario o a admin del festival."""
    attendee = attendee_service.get_or_issue_code(db, attendee_id)
    if attendee is None:
        raise HTTPException(status_code=404, detail="Asistente no encontrado")
    event = get_or_404(db, Event, attendee.event_id, "Event")
    owner = attendee.user_id == current_user.id
    if not owner and attendee.reservation_id is not None:
        res = db.query(EventReservation).filter(EventReservation.id == attendee.reservation_id).first()
        owner = bool(res and res.user_id == current_user.id)
    if not owner and not is_admin(current_user):
        require_festival_admin(db, current_user, event.festival_id)
    return EventTicketCodeResponse(
        attendee_id=attendee.id,
        event_id=attendee.event_id,
        code=attendee.ticket_code or "",
        status=attendee.status,
    )


@router.post("/events/{event_id}/check-in", response_model=EventCheckInResponse)
def check_in_by_code(
    event_id: int,
    body: EventCheckInRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Valida un código de entrada en la puerta del evento."""
    event = get_or_404(db, Event, event_id, "Event")
    require_festival_admin(db, current_user, event.festival_id)
    att = attendee_service.check_in_by_code(db, event_id, body.code, actor_user_id=current_user.id)
    return EventCheckInResponse(
        attendee_id=att.id,
        event_id=att.event_id,
        status=att.status,
        checked_in_at=att.checked_in_at,
        user_id=att.user_id,
        guest_name=att.guest_name,
    )


@router.get("/events/{event_id}/attendees/counts", response_model=dict)
def get_attendee_counts(event_id: int, db: Session = Depends(get_db)):
    get_or_404(db, Event, event_id, "Event")
    return attendee_service.get_attendee_counts(db, event_id)


@router.get("/events/{event_id}/attendees/export/csv")
def export_event_attendees_csv(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    event = load_event_for_attendee_export(db, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Evento no encontrado")
    require_festival_admin(db, current_user, event.festival_id)
    csv_buffer = export_attendees_csv(event)
    return StreamingResponse(
        iter([csv_buffer.getvalue().encode("utf-8-sig")]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=attendees.csv"},
    )


@router.delete("/attendees/{attendee_id}")
def delete_attendee(
    attendee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, EventAttendee, attendee_id, "Attendee")
    event = get_or_404(db, Event, existing.event_id, "Event")
    if existing.user_id != current_user.id and not is_admin(current_user):
        require_festival_admin(db, current_user, event.festival_id)
    result = attendee_service.delete_with_seat_release(db, attendee_id)
    if not result:
        raise HTTPException(status_code=404, detail="Asistente no encontrado")
    return {"message": "Attendee removed"}


# ===========================
# Asignación VIP/invitados
# ===========================


@router.post("/events/{event_id}/assign-vip", response_model=EventAttendeeResponse, status_code=201)
def assign_vip(
    event_id: int,
    user_id: int = Query(...),
    seat_id: int | None = None,
    ticket_type_id: int | None = None,
    is_hidden: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    event = get_or_404(db, Event, event_id, "Event")
    require_festival_admin(db, current_user, event.festival_id)
    get_or_404(db, User, user_id, "User")
    if seat_id:
        seat = get_or_404(db, EventSeat, seat_id, "Seat")
        if seat.status != SeatStatus.AVAILABLE.value:
            raise HTTPException(status_code=400, detail="El asiento no está disponible")
    return attendee_service.assign_vip(db, event_id, user_id, current_user.id, seat_id, ticket_type_id, is_hidden)


# ===========================
# Inscripciones propias del usuario
# ===========================


@router.get("/users/me/events/", response_model=list[EventResponse])
def get_my_events(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return attendee_service.get_events_for_user(db, current_user.id)


@router.get("/users/me/events/{event_id}/reservation", response_model=EventReservationResponse)
def get_my_reservation(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    reservation = reservation_service.get_by_user_and_event(db, current_user.id, event_id)
    if not reservation:
        raise HTTPException(status_code=404, detail="No se encontró ninguna reserva")
    return reservation
