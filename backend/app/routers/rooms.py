"""Router de salas reutilizables (plantillas de sala desacopladas del evento)."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models.event import Room
from app.models.user import User
from app.routers.dependencies import get_or_404
from app.routers.permissions import is_admin, require_festival_admin
from app.schemas.event import RoomCreate, RoomPage, RoomResponse, RoomUpdate
from app.services.base_service import BaseService

router = APIRouter()
room_service = BaseService[Room, RoomCreate, RoomUpdate](Room)


def _require_room_admin(db: Session, user: User, festival_id: int | None) -> None:
    if festival_id is None:
        if not is_admin(user):
            raise HTTPException(status_code=403, detail="Permisos insuficientes")
        return
    require_festival_admin(db, user, festival_id)


@router.get("/rooms/", response_model=RoomPage)
def list_rooms(
    festival_id: int | None = None,
    include_templates: bool = True,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Lista salas del festival y, por defecto, plantillas globales."""
    query = db.query(Room).filter(Room.is_active.is_(True))
    if festival_id is not None:
        if include_templates:
            query = query.filter((Room.festival_id == festival_id) | Room.festival_id.is_(None))
        else:
            query = query.filter(Room.festival_id == festival_id)
    return room_service.paginate(query.order_by(Room.name), page, size)


@router.get("/rooms/{room_id}", response_model=RoomResponse)
def get_room(room_id: int, db: Session = Depends(get_db)):
    return get_or_404(db, Room, room_id, "Room")


@router.post("/rooms/", response_model=RoomResponse, status_code=201)
def create_room(
    body: RoomCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_room_admin(db, current_user, body.festival_id)
    return room_service.create(db, body)


@router.put("/rooms/{room_id}", response_model=RoomResponse)
def update_room(
    room_id: int,
    body: RoomUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    room = get_or_404(db, Room, room_id, "Room")
    _require_room_admin(db, current_user, room.festival_id)
    updated = room_service.update(db, room_id, body)
    if not updated:
        raise HTTPException(status_code=404, detail="Sala no encontrada")
    return updated


@router.delete("/rooms/{room_id}")
def delete_room(
    room_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    room = get_or_404(db, Room, room_id, "Room")
    _require_room_admin(db, current_user, room.festival_id)
    room_service.delete(db, room_id)
    return {"message": "Room deleted"}
