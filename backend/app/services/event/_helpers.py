from sqlalchemy.orm import Session

from app.models.event import EventSeat, SeatStatus


def claim_seat(db: Session, seat_id: int, event_id: int) -> bool:
    """Reclama atómicamente una butaca disponible de *event_id*; False si ya estaba ocupada."""
    updated = (
        db.query(EventSeat)
        .filter(
            EventSeat.id == seat_id,
            EventSeat.event_id == event_id,
            EventSeat.status == SeatStatus.AVAILABLE.value,
        )
        .update({"status": SeatStatus.ASSIGNED.value}, synchronize_session=False)
    )
    return bool(updated)
