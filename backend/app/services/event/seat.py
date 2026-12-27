"""Servicio de eventos: lógica de negocio de eventos, entradas, butacas y gestión de asistentes."""

from sqlalchemy.orm import Session

from app.models.event import (
    EventSeat,
    SeatStatus,
)
from app.schemas.event import (
    EventSeatCreate,
    EventSeatBulkCreate,
    EventSeatUpdate,
)
from app.services.base_service import BaseService


class EventSeatService(BaseService[EventSeat, EventSeatCreate, EventSeatUpdate]):
    def __init__(self):
        super().__init__(EventSeat)

    def get_by_event(self, db: Session, event_id: int, section: str | None = None) -> list[EventSeat]:
        query = db.query(EventSeat).filter(EventSeat.event_id == event_id)
        if section:
            query = query.filter(EventSeat.section == section)
        return query.order_by(EventSeat.section, EventSeat.row_label, EventSeat.number).all()

    def get_by_event_paginated(
        self,
        db: Session,
        event_id: int,
        page: int,
        size: int,
        section: str | None = None,
    ) -> dict:
        query = db.query(EventSeat).filter(EventSeat.event_id == event_id)
        if section:
            query = query.filter(EventSeat.section == section)
        return self.paginate(query.order_by(EventSeat.section, EventSeat.row_label, EventSeat.number), page, size)

    def bulk_create(self, db: Session, event_id: int, bulk: EventSeatBulkCreate) -> list[EventSeat]:
        existing = {
            (row_label, number)
            for row_label, number in db.query(EventSeat.row_label, EventSeat.number)
            .filter(EventSeat.event_id == event_id, EventSeat.section == bulk.section)
            .all()
        }
        spacing_x = 40
        spacing_y = 40
        created = []
        for row_idx, row_label in enumerate(bulk.rows):
            for i in range(bulk.start_number, bulk.start_number + bulk.numbers_per_row):
                number = i
                if (row_label, number) in existing:
                    continue
                label = f"{bulk.prefix or ''}{row_label}{number}" if bulk.prefix else None
                seat = EventSeat(
                    event_id=event_id,
                    section=bulk.section,
                    row_label=row_label,
                    number=number,
                    label=label or f"{row_label}{number}",
                    ticket_type_id=bulk.ticket_type_id,
                    is_accessible=False,
                    x_position=float(i - bulk.start_number) * spacing_x + 20,
                    y_position=float(row_idx) * spacing_y + 20,
                )
                created.append(seat)
        if not created:
            return created
        try:
            db.add_all(created)
            db.commit()
        except Exception:
            db.rollback()
            raise
        for seat in created:
            db.refresh(seat)
        return created

    def get_sections(self, db: Session, event_id: int) -> list[str]:
        results = (
            db.query(EventSeat.section)
            .filter(
                EventSeat.event_id == event_id,
                EventSeat.section.isnot(None),
            )
            .distinct()
            .all()
        )
        return [r[0] for r in results if r[0]]

    def get_seat_counts(self, db: Session, event_id: int) -> dict:
        total = db.query(EventSeat).filter(EventSeat.event_id == event_id).count()
        available = (
            db.query(EventSeat)
            .filter(
                EventSeat.event_id == event_id,
                EventSeat.status == SeatStatus.AVAILABLE.value,
            )
            .count()
        )
        occupied = total - available
        return {"total": total, "available": available, "occupied": occupied}

    def assign_seat(self, db: Session, seat_id: int, attendee_id: int) -> EventSeat | None:
        seat = self.get(db, seat_id)
        if not seat or seat.status != SeatStatus.AVAILABLE.value:
            return None
        seat.status = SeatStatus.ASSIGNED.value
        db.commit()
        db.refresh(seat)
        return seat

    def release_seat(self, db: Session, seat_id: int) -> EventSeat | None:
        seat = self.get(db, seat_id)
        if not seat:
            return None
        seat.status = SeatStatus.AVAILABLE.value
        seat.attendee = None
        db.commit()
        db.refresh(seat)
        return seat
