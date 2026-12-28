"""Servicio de eventos: lógica de negocio de eventos, entradas, butacas y gestión de asistentes."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.event import (
    Event,
    EventSeat,
    EventAttendee,
    SeatStatus,
    AttendeeStatus,
)
from app.errors import AppError
from app.models.user import User
from app.schemas.event import (
    EventAttendeeCreate,
    EventAttendeeUpdate,
)
from app.services.audit_service import AuditService
from app.services.base_service import BaseService
from app.services.event._helpers import claim_seat
from app.services.event.codes import issue_ticket_code
from app.services.event.counters import _adjust


class EventAttendeeService(BaseService[EventAttendee, EventAttendeeCreate, EventAttendeeUpdate]):
    def __init__(self):
        super().__init__(EventAttendee)

    def get_by_event(
        self,
        db: Session,
        event_id: int,
        status: str | None = None,
        include_hidden: bool = False,
    ) -> list[EventAttendee]:
        query = db.query(EventAttendee).filter(EventAttendee.event_id == event_id)
        if status:
            query = query.filter(EventAttendee.status == status)
        if not include_hidden:
            query = query.filter(~EventAttendee.is_hidden)
        return query.order_by(EventAttendee.created_at).all()

    def get_by_event_paginated(
        self,
        db: Session,
        event_id: int,
        page: int,
        size: int,
        status: str | None = None,
        include_hidden: bool = False,
    ) -> dict:
        query = (
            db.query(EventAttendee)
            .options(
                selectinload(EventAttendee.user).selectinload(User.user_roles),
                selectinload(EventAttendee.user).selectinload(User.user_participant_tags),
                selectinload(EventAttendee.seat),
                selectinload(EventAttendee.ticket_type),
            )
            .filter(EventAttendee.event_id == event_id)
        )
        if status:
            query = query.filter(EventAttendee.status == status)
        if not include_hidden:
            query = query.filter(~EventAttendee.is_hidden)
        return self.paginate(query.order_by(EventAttendee.created_at), page, size)

    def get_events_for_user(self, db: Session, user_id: int) -> list[Event]:
        attendee_ids = select(EventAttendee.event_id).where(EventAttendee.user_id == user_id)
        return db.query(Event).filter(Event.id.in_(attendee_ids)).all()

    def create_with_seat(
        self,
        db: Session,
        obj_in: EventAttendeeCreate,
        event_id: int,
        invited_by: int,
    ) -> EventAttendee:
        if obj_in.seat_id and not claim_seat(db, obj_in.seat_id, event_id):
            raise AppError(409, "El asiento no está disponible", code="seat_unavailable")

        data = obj_in.model_dump()
        data["event_id"] = event_id
        data["invited_by"] = invited_by
        data["ticket_code"] = issue_ticket_code()
        db_obj = EventAttendee(**data)
        db.add(db_obj)
        if db_obj.reservation_id is None:
            _adjust(db, db_obj.ticket_type_id, "assigned_count", 1)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(self, db: Session, id: int, obj_in: EventAttendeeUpdate) -> EventAttendee | None:
        db_obj = self.get(db, id)
        if not db_obj:
            return None
        previous_tt = db_obj.ticket_type_id
        for field, value in self._dump(obj_in, exclude_unset=True).items():
            setattr(db_obj, field, value)
        if db_obj.reservation_id is None and previous_tt != db_obj.ticket_type_id:
            _adjust(db, previous_tt, "assigned_count", -1)
            _adjust(db, db_obj.ticket_type_id, "assigned_count", 1)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def delete_with_seat_release(self, db: Session, attendee_id: int) -> bool:
        db_obj = self.get(db, attendee_id)
        if not db_obj:
            return False
        if db_obj.seat_id:
            seat = db.query(EventSeat).filter(EventSeat.id == db_obj.seat_id).first()
            if seat:
                seat.status = SeatStatus.AVAILABLE.value
        if db_obj.reservation_id is None:
            _adjust(db, db_obj.ticket_type_id, "assigned_count", -1)
        db.delete(db_obj)
        db.commit()
        return True

    def assign_vip(
        self,
        db: Session,
        event_id: int,
        user_id: int,
        invited_by: int,
        seat_id: int | None = None,
        ticket_type_id: int | None = None,
        is_hidden: bool = False,
    ) -> EventAttendee:
        """Assign a VIP/guest/organizer seat to a user."""
        attendee = EventAttendee(
            event_id=event_id,
            user_id=user_id,
            seat_id=seat_id,
            ticket_type_id=ticket_type_id,
            invited_by=invited_by,
            is_hidden=is_hidden,
            status=AttendeeStatus.REGISTERED.value,
            ticket_code=issue_ticket_code(),
        )
        db.add(attendee)
        _adjust(db, ticket_type_id, "assigned_count", 1)
        if seat_id:
            seat = db.query(EventSeat).filter(EventSeat.id == seat_id).first()
            if seat and seat.status == SeatStatus.AVAILABLE.value:
                seat.status = SeatStatus.ASSIGNED.value
        db.commit()
        db.refresh(attendee)
        return attendee

    def check_in(self, db: Session, attendee_id: int) -> EventAttendee | None:
        att = self.get(db, attendee_id)
        if not att:
            return None
        att.status = AttendeeStatus.ATTENDED.value
        att.checked_in_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(att)
        return att

    def get_or_issue_code(self, db: Session, attendee_id: int) -> EventAttendee | None:
        """Emite un código opaco si el asistente es legacy y aún no tiene uno."""
        att = self.get(db, attendee_id)
        if not att:
            return None
        if not att.ticket_code:
            att.ticket_code = issue_ticket_code()
            db.commit()
            db.refresh(att)
        return att

    def check_in_by_code(
        self,
        db: Session,
        event_id: int,
        code: str,
        actor_user_id: int | None = None,
    ) -> EventAttendee:
        """Valida un código de entrada en la puerta del evento."""
        code = (code or "").strip()
        if not code or len(code) > 64:
            raise AppError(404, "Código de entrada no válido", code="ticket_code_invalid")
        att = (
            db.query(EventAttendee)
            .filter(EventAttendee.event_id == event_id, EventAttendee.ticket_code == code)
            .first()
        )
        if not att:
            raise AppError(404, "Código de entrada no válido", code="ticket_code_invalid")
        if att.status == AttendeeStatus.CANCELLED.value:
            raise AppError(409, "La entrada está cancelada", code="ticket_cancelled")
        if att.status == AttendeeStatus.ATTENDED.value:
            raise AppError(409, "La entrada ya fue validada", code="already_checked_in")
        att.status = AttendeeStatus.ATTENDED.value
        att.checked_in_at = datetime.now(timezone.utc)
        AuditService().log(
            db,
            "event.check_in",
            actor_user_id=actor_user_id,
            detail={"event_id": event_id, "attendee_id": att.id},
        )
        db.commit()
        db.refresh(att)
        return att

    def get_attendee_counts(self, db: Session, event_id: int) -> dict:
        total = db.query(EventAttendee).filter(EventAttendee.event_id == event_id).count()
        attended = (
            db.query(EventAttendee)
            .filter(
                EventAttendee.event_id == event_id,
                EventAttendee.status == AttendeeStatus.ATTENDED.value,
            )
            .count()
        )
        no_show = (
            db.query(EventAttendee)
            .filter(
                EventAttendee.event_id == event_id,
                EventAttendee.status == AttendeeStatus.NO_SHOW.value,
            )
            .count()
        )
        registered = (
            db.query(EventAttendee)
            .filter(
                EventAttendee.event_id == event_id,
                EventAttendee.status == AttendeeStatus.REGISTERED.value,
            )
            .count()
        )
        return {
            "total": total,
            "attended": attended,
            "no_show": no_show,
            "registered": registered,
        }
