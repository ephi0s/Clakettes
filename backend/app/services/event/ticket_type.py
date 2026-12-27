"""Servicio de eventos: lógica de negocio de eventos, entradas, butacas y gestión de asistentes."""

from sqlalchemy.orm import Session

from app.models.event import (
    EventTicketType,
)
from app.schemas.event import (
    EventTicketTypeCreate,
    EventTicketTypeUpdate,
)
from app.services.base_service import BaseService


class EventTicketTypeService(BaseService[EventTicketType, EventTicketTypeCreate, EventTicketTypeUpdate]):
    def __init__(self):
        super().__init__(EventTicketType)

    def create(self, db: Session, obj_in: EventTicketTypeCreate, **extra_fields) -> EventTicketType:
        data = obj_in.model_dump()
        data.update(extra_fields)
        db_obj = EventTicketType(**data)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def get_by_event(self, db: Session, event_id: int) -> list[EventTicketType]:
        return (
            db.query(EventTicketType)
            .filter(EventTicketType.event_id == event_id)
            .order_by(EventTicketType.sort_order)
            .all()
        )

    def get_by_event_paginated(self, db: Session, event_id: int, page: int, size: int) -> dict:
        query = db.query(EventTicketType).filter(EventTicketType.event_id == event_id)
        return self.paginate(query.order_by(EventTicketType.sort_order), page, size)
