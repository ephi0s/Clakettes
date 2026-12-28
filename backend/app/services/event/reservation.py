"""Servicio de eventos: lógica de negocio de eventos, entradas, butacas y gestión de asistentes."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.event import (
    Event,
    EventSeat,
    EventReservation,
    EventAttendee,
    SeatStatus,
)
from app.schemas.event import (
    EventReservationCreate,
    EventReservationUpdate,
)
from app.services.base_service import BaseService
from app.services.event.codes import issue_ticket_code
from app.services.event.counters import adjust_for_reservation


class EventReservationService(BaseService[EventReservation, EventReservationCreate, EventReservationUpdate]):
    def __init__(self):
        super().__init__(EventReservation)

    def get_by_event(
        self,
        db: Session,
        event_id: int,
        status: str | None = None,
    ) -> list[EventReservation]:
        query = db.query(EventReservation).filter(EventReservation.event_id == event_id)
        if status:
            query = query.filter(EventReservation.status == status)
        return query.order_by(EventReservation.created_at.desc()).all()

    def get_by_event_paginated(
        self,
        db: Session,
        event_id: int,
        page: int,
        size: int,
        status: str | None = None,
    ) -> dict:
        query = db.query(EventReservation).filter(EventReservation.event_id == event_id)
        if status:
            query = query.filter(EventReservation.status == status)
        return self.paginate(query.order_by(EventReservation.created_at.desc()), page, size)

    def get_by_user_and_event(self, db: Session, user_id: int, event_id: int) -> EventReservation | None:
        return (
            db.query(EventReservation)
            .filter(
                EventReservation.event_id == event_id,
                EventReservation.user_id == user_id,
            )
            .first()
        )

    def create_with_attendees(
        self,
        db: Session,
        user_id: int,
        obj_in: EventReservationCreate,
    ) -> EventReservation | None:
        event = db.query(Event).filter(Event.id == obj_in.event_id, Event.is_active).first()
        if not event:
            return None

        reservation = EventReservation(
            event_id=obj_in.event_id,
            user_id=user_id,
            created_by=user_id,
            total_quantity=len(obj_in.attendees) or 1,
            notes=obj_in.notes,
        )
        seat_ids = [att.seat_id for att in obj_in.attendees if att.seat_id]
        if len(set(seat_ids)) != len(seat_ids):
            return None
        if seat_ids:
            claimed = (
                db.query(EventSeat)
                .filter(
                    EventSeat.id.in_(seat_ids),
                    EventSeat.event_id == obj_in.event_id,
                    EventSeat.status == SeatStatus.AVAILABLE.value,
                )
                .update({"status": SeatStatus.ASSIGNED.value}, synchronize_session=False)
            )
            if claimed != len(seat_ids):
                db.rollback()
                return None

        db.add(reservation)
        db.flush()

        for att_data in obj_in.attendees:
            attendee = EventAttendee(
                event_id=obj_in.event_id,
                reservation_id=reservation.id,
                user_id=att_data.user_id,
                seat_id=att_data.seat_id,
                ticket_type_id=att_data.ticket_type_id,
                is_guest=att_data.is_guest,
                guest_name=att_data.guest_name,
                guest_email=att_data.guest_email,
                guest_phone=att_data.guest_phone,
                is_hidden=att_data.is_hidden,
                notes=att_data.notes,
                ticket_code=issue_ticket_code(),
            )
            db.add(attendee)
        db.flush()
        adjust_for_reservation(db, reservation, "reserved_count", 1)

        db.commit()
        db.refresh(reservation)
        return reservation

    def confirm(self, db: Session, reservation_id: int) -> EventReservation | None:
        res = self.get(db, reservation_id)
        if not res or res.status != "pending":
            return None
        adjust_for_reservation(db, res, "reserved_count", -1)
        adjust_for_reservation(db, res, "sold_count", 1)
        res.status = "confirmed"
        res.confirmed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(res)
        return res

    def cancel(self, db: Session, reservation_id: int) -> EventReservation | None:
        res = self.get(db, reservation_id)
        if not res or res.status == "cancelled":
            return None
        if res.status == "confirmed":
            adjust_for_reservation(db, res, "sold_count", -1)
        elif res.status == "pending":
            adjust_for_reservation(db, res, "reserved_count", -1)
        res.status = "cancelled"
        res.cancelled_at = datetime.now(timezone.utc)
        db.query(EventAttendee).filter(EventAttendee.reservation_id == res.id).update(
            {"status": "cancelled"}, synchronize_session=False
        )
        seat_ids = [att.seat_id for att in res.attendees if att.seat_id]
        if seat_ids:
            db.query(EventSeat).filter(EventSeat.id.in_(seat_ids)).update(
                {"status": SeatStatus.AVAILABLE.value}, synchronize_session=False
            )
        db.commit()
        db.refresh(res)
        return res
