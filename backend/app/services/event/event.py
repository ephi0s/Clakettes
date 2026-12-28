"""Servicio de eventos: lógica de negocio de eventos, entradas, butacas y gestión de asistentes."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session, selectinload

from app.models.event import (
    Event,
    EventAttendee,
)
from app.models.role import Role
from app.schemas.event import (
    EventCreate,
    EventUpdate,
)
from app.services.base_service import BaseService


class EventService(BaseService[Event, EventCreate, EventUpdate]):
    def __init__(self):
        super().__init__(Event)

    def create(self, db: Session, obj_in: EventCreate, **extra_fields) -> Event:
        data = obj_in.model_dump()
        data.pop("visible_role_ids", None)
        screening_ids = data.pop("screening_shortfilm_ids", None) or []
        self._assert_screenings_in_festival(db, data["festival_id"], screening_ids)
        data.update(extra_fields)
        db_obj = Event(**data)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        if screening_ids:
            self.set_screenings(db, db_obj, screening_ids)
        return db_obj

    def find_conflict(
        self,
        db: Session,
        festival_id: int,
        venue: str | None,
        start: datetime,
        end: datetime | None,
        exclude_event_id: int | None = None,
        room_id: int | None = None,
    ) -> Event | None:
        """Detecta solapamientos por sala reutilizable o por `venue` textual legado."""
        from app.models.event import Room

        end_eff = end or start
        q = db.query(Event).filter(
            Event.festival_id == festival_id,
            Event.is_active.is_(True),
            Event.start_date <= end_eff,
        )
        if exclude_event_id is not None:
            q = q.filter(Event.id != exclude_event_id)
        if room_id is not None:
            room = db.query(Room).filter(Room.id == room_id).first()
            if room is None:
                return None
            q = q.filter((Event.room_id == room_id) | ((Event.room_id.is_(None)) & (Event.venue == room.name)))
        elif venue and venue.strip():
            q = q.filter((Event.venue == venue) | Event.room.has(Room.name == venue))
        else:
            return None
        for cand in q.all():
            cand_end = cand.end_date or cand.start_date
            if cand.start_date <= end_eff and cand_end >= start:
                return cand
        return None

    def _assert_screenings_in_festival(self, db: Session, festival_id: int, shortfilm_ids: list[int]) -> None:
        from app.models.shortfilm import ShortFilm

        if not shortfilm_ids:
            return
        valid = {
            film_id
            for (film_id,) in db.query(ShortFilm.id)
            .filter(ShortFilm.id.in_(shortfilm_ids), ShortFilm.festival_id == festival_id)
            .all()
        }
        invalid = [film_id for film_id in shortfilm_ids if film_id not in valid]
        if invalid:
            raise ValueError(f"Los cortometrajes no pertenecen al festival {festival_id}: {invalid}")

    def set_screenings(self, db: Session, event: Event, shortfilm_ids: list[int]) -> Event:
        from app.models.event_screening import EventScreening
        from app.models.shortfilm import ShortFilm
        from app.enums import ScreeningStatus

        wanted = list(dict.fromkeys(shortfilm_ids))
        if wanted:
            found = {
                s.id
                for s in db.query(ShortFilm)
                .filter(ShortFilm.id.in_(wanted), ShortFilm.festival_id == event.festival_id)
                .all()
            }
            invalid = [i for i in wanted if i not in found]
            if invalid:
                raise ValueError(f"Los cortometrajes no pertenecen al festival {event.festival_id}: {invalid}")
            wanted = [i for i in wanted if i in found]
        previous = {
            row.shortfilm_id: {
                "status": row.status,
                "status_reason": row.status_reason,
                "jury_notes": row.jury_notes,
                "minutes": row.minutes,
                "annotation": row.annotation,
                "annotated_by": row.annotated_by,
                "annotated_at": row.annotated_at,
            }
            for row in db.query(EventScreening).filter(EventScreening.event_id == event.id).all()
        }
        db.query(EventScreening).filter(EventScreening.event_id == event.id).delete()
        for pos, sid in enumerate(wanted):
            prev = previous.get(sid) or {}
            db.add(
                EventScreening(
                    event_id=event.id,
                    shortfilm_id=sid,
                    sort_order=pos,
                    status=prev.get("status") or ScreeningStatus.PENDING.value,
                    status_reason=prev.get("status_reason"),
                    jury_notes=prev.get("jury_notes"),
                    minutes=prev.get("minutes"),
                    annotation=prev.get("annotation"),
                    annotated_by=prev.get("annotated_by"),
                    annotated_at=prev.get("annotated_at"),
                )
            )
        db.commit()
        db.refresh(event)
        return event

    def get_screenings(self, db: Session, event_id: int, status: str | None = None) -> list:
        from app.models.event_screening import EventScreening

        query = (
            db.query(EventScreening)
            .options(selectinload(EventScreening.shortfilm))
            .filter(EventScreening.event_id == event_id)
        )
        if status:
            query = query.filter(EventScreening.status == status)
        return query.order_by(EventScreening.sort_order).all()

    def set_screening_status(
        self,
        db: Session,
        event_id: int,
        shortfilm_id: int,
        status: str,
        status_reason: str | None = None,
    ):
        from app.models.event_screening import EventScreening
        from app.enums import ScreeningStatus

        row = (
            db.query(EventScreening)
            .filter(EventScreening.event_id == event_id, EventScreening.shortfilm_id == shortfilm_id)
            .first()
        )
        if not row:
            return None
        row.status = status
        row.status_reason = status_reason if status == ScreeningStatus.DISQUALIFIED.value else None
        db.commit()
        db.refresh(row)
        return row

    def set_screening_notes(
        self,
        db: Session,
        event_id: int,
        shortfilm_id: int,
        jury_notes: str | None,
        minutes: str | None,
        annotation: str | None,
        annotated_by: int,
    ):
        from app.models.event_screening import EventScreening

        row = (
            db.query(EventScreening)
            .filter(EventScreening.event_id == event_id, EventScreening.shortfilm_id == shortfilm_id)
            .first()
        )
        if not row:
            return None
        row.jury_notes = jury_notes
        row.minutes = minutes
        row.annotation = annotation
        row.annotated_by = annotated_by
        row.annotated_at = datetime.now(timezone.utc) if (jury_notes or minutes or annotation) else None
        db.commit()
        db.refresh(row)
        return row

    def occupancy(self, db: Session, event: Event) -> dict:
        registered = (
            db.query(EventAttendee)
            .filter(EventAttendee.event_id == event.id, EventAttendee.status != "cancelled")
            .count()
        )
        capacity = event.capacity
        return {
            "attendee_count": registered,
            "capacity": capacity,
            "available_capacity": (capacity - registered) if capacity is not None else None,
            "is_full": capacity is not None and registered >= capacity,
        }

    def update(self, db: Session, id: int, obj_in: EventUpdate) -> Event | None:
        """Actualización parcial.

        ``visible_role_ids`` es una propiedad calculada del modelo, así que se excluye
        aquí y se aplica por separado mediante :meth:`set_visible_roles`.
        """
        data = obj_in.model_dump(exclude_unset=True)
        role_ids = data.pop("visible_role_ids", None)
        screening_ids = data.pop("screening_shortfilm_ids", None)
        db_obj = self.get(db, id)
        if not db_obj:
            return None
        for field, value in data.items():
            setattr(db_obj, field, value)
        db.commit()
        db.refresh(db_obj)
        if role_ids is not None:
            db_obj = self.set_visible_roles(db, db_obj, role_ids)
        if screening_ids is not None:
            db_obj = self.set_screenings(db, db_obj, screening_ids)
        return db_obj

    def set_visible_roles(self, db: Session, event: Event, role_ids: list[int] | None) -> Event:
        """Sustituye los roles autorizados a ver *event*.

        Los IDs que no existen se ignoran; una lista vacía significa que ningún titular
        de rol puede ver el evento, que es la lectura segura de ``ROLES`` sin selección.
        """
        if role_ids is None:
            return event
        wanted = set(role_ids)
        if wanted:
            found = db.query(Role).filter(Role.id.in_(wanted), Role.is_active.is_(True)).all()
            event.visibility_roles = found
        else:
            event.visibility_roles = []
        db.commit()
        db.refresh(event)
        return event

    def get_by_festival(
        self,
        db: Session,
        festival_id: int,
        is_active: bool | None = None,
        is_public: bool | None = None,
        event_type: str | None = None,
    ) -> list[Event]:
        query = db.query(Event).filter(Event.festival_id == festival_id)
        if is_active is not None:
            query = query.filter(Event.is_active == is_active)
        if is_public is not None:
            query = query.filter(Event.is_public == is_public)
        if event_type:
            query = query.filter(Event.event_type == event_type)
        return query.order_by(Event.start_date, Event.sort_order).all()

    def get_by_festival_paginated(
        self,
        db: Session,
        festival_id: int,
        page: int,
        size: int,
        is_active: bool | None = None,
        is_public: bool | None = None,
        event_type: str | None = None,
        start_date_from: datetime | None = None,
        start_date_to: datetime | None = None,
        venue: str | None = None,
    ) -> dict:
        query = db.query(Event).filter(Event.festival_id == festival_id)
        if is_active is not None:
            query = query.filter(Event.is_active == is_active)
        if is_public is not None:
            query = query.filter(Event.is_public == is_public)
        if event_type:
            query = query.filter(Event.event_type == event_type)
        if start_date_from is not None:
            query = query.filter(Event.start_date >= start_date_from)
        if start_date_to is not None:
            query = query.filter(Event.start_date <= start_date_to)
        if venue:
            query = query.filter(Event.venue == venue)
        return self.paginate(query.order_by(Event.start_date, Event.sort_order), page, size)

    def get_by_date_range(
        self,
        db: Session,
        festival_id: int,
        start: datetime,
        end: datetime,
    ) -> list[Event]:
        return (
            db.query(Event)
            .filter(
                Event.festival_id == festival_id,
                Event.start_date >= start,
                Event.start_date <= end,
            )
            .order_by(Event.start_date)
            .all()
        )
