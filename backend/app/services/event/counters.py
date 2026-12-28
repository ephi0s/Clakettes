"""Contadores de disponibilidad de EventTicketType.

Semántica acordada para ticketing propio:
- ``reserved_count``: plazas en reserva ``pending`` (no pagadas).
- ``sold_count``: plazas en reserva ``confirmed`` (pagadas).
- ``assigned_count``: plazas asignadas manualmente (VIP/invitados sin reserva).
"""

from sqlalchemy.orm import Session

from app.models.event import EventAttendee, EventReservation, EventTicketType

VALID_FIELDS = frozenset({"reserved_count", "sold_count", "assigned_count"})


def _adjust(db: Session, ticket_type_id: int | None, field: str, delta: int) -> None:
    if ticket_type_id is None or delta == 0:
        return
    if field not in VALID_FIELDS:
        raise ValueError(f"Contador desconocido: {field}")
    tt = db.query(EventTicketType).filter(EventTicketType.id == ticket_type_id).first()
    if tt is None:
        return
    setattr(tt, field, max(0, (getattr(tt, field) or 0) + delta))


def adjust_for_attendees(
    db: Session,
    attendees: list[EventAttendee],
    field: str,
    delta: int,
) -> None:
    for att in attendees:
        _adjust(db, att.ticket_type_id, field, delta)


def adjust_for_reservation(db: Session, reservation: EventReservation, field: str, delta: int) -> None:
    attendees = db.query(EventAttendee).filter(EventAttendee.reservation_id == reservation.id).all()
    adjust_for_attendees(db, attendees, field, delta)
