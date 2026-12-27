"""Router de gestión de etiquetas de participante."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user
from app.schemas.participant_tag import (
    ParticipantTagCreate,
    ParticipantTagUpdate,
    ParticipantTagResponse,
    ParticipantTagsPage,
    FestivalParticipantTagCreate,
    FestivalParticipantTagUpdate,
    FestivalParticipantTagResponse,
    FestivalParticipantTagsPage,
)
from app.services.participant_tag_service import ParticipantTagService, FestivalParticipantTagService
from app.routers.permissions import require_admin, require_festival_admin
from app.routers.dependencies import get_or_404
from app.models.user import User
from app.models.participant_tag import ParticipantTag
from app.models.festival import Festival

router = APIRouter()

tag_service = ParticipantTagService()
festival_tag_service = FestivalParticipantTagService()


@router.get("/participant-tags/", response_model=ParticipantTagsPage)
def list_participant_tags(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    category: str | None = None,
    db: Session = Depends(get_db),
):
    return tag_service.get_all_paginated(db, page, size, category)


@router.post("/participant-tags/", response_model=ParticipantTagResponse, status_code=201)
def create_participant_tag(
    tag: ParticipantTagCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin(current_user, db)
    if tag_service.get_by_name(db, tag.name):
        raise HTTPException(status_code=400, detail="La etiqueta ya existe")
    return tag_service.create(db, tag)


@router.get("/participant-tags/{tag_id}", response_model=ParticipantTagResponse)
def get_participant_tag(tag_id: int, db: Session = Depends(get_db)):
    tag = get_or_404(db, ParticipantTag, tag_id, "Tag")
    return tag


@router.put("/participant-tags/{tag_id}", response_model=ParticipantTagResponse)
def update_participant_tag(
    tag_id: int,
    tag: ParticipantTagUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin(current_user, db)
    updated = tag_service.update(db, tag_id, tag)
    if not updated:
        raise HTTPException(status_code=404, detail="Etiqueta no encontrada")
    return updated


@router.delete("/participant-tags/{tag_id}")
def delete_participant_tag(
    tag_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin(current_user, db)
    deleted = tag_service.delete(db, tag_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Etiqueta no encontrada")
    return {"message": "Tag deleted"}


@router.get("/festivals/{festival_id}/participant-tags/", response_model=FestivalParticipantTagsPage)
def list_festival_participant_tags(
    festival_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    get_or_404(db, Festival, festival_id, "Festival")
    result = festival_tag_service.get_by_festival_paginated(db, festival_id, page, size)
    enriched = []
    for fpt in result["items"]:
        fpt_data = {c.name: getattr(fpt, c.name) for c in fpt.__table__.columns}
        enriched.append({**fpt_data, "tag": fpt.tag})
    return {"items": enriched, "total": result["total"], "page": page, "size": size, "pages": result["pages"]}


@router.post(
    "/festivals/{festival_id}/participant-tags/", response_model=FestivalParticipantTagResponse, status_code=201
)
def create_festival_participant_tag(
    festival_id: int,
    fpt: FestivalParticipantTagCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Festival, festival_id, "Festival")
    require_festival_admin(db, current_user, festival_id)
    get_or_404(db, ParticipantTag, fpt.tag_id, "Tag")
    data = fpt.model_dump()
    data["festival_id"] = festival_id
    existing = festival_tag_service.get_by_festival_and_tag(db, festival_id, fpt.tag_id)
    if existing:
        raise HTTPException(status_code=400, detail="La etiqueta del festival ya está configurada")
    create_data = FestivalParticipantTagCreate(**data)
    return festival_tag_service.create(db, create_data)


@router.put("/festivals/{festival_id}/participant-tags/{fpt_id}", response_model=FestivalParticipantTagResponse)
def update_festival_participant_tag(
    festival_id: int,
    fpt_id: int,
    fpt: FestivalParticipantTagUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Festival, festival_id, "Festival")
    existing = festival_tag_service.get(db, fpt_id)
    if not existing or existing.festival_id != festival_id:
        raise HTTPException(status_code=404, detail="Etiqueta de festival no encontrada")
    require_festival_admin(db, current_user, festival_id)
    updated = festival_tag_service.update(db, fpt_id, fpt)
    return updated


@router.delete("/festivals/{festival_id}/participant-tags/{fpt_id}")
def delete_festival_participant_tag(
    festival_id: int,
    fpt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Festival, festival_id, "Festival")
    existing = festival_tag_service.get(db, fpt_id)
    if not existing or existing.festival_id != festival_id:
        raise HTTPException(status_code=404, detail="Etiqueta de festival no encontrada")
    require_festival_admin(db, current_user, festival_id)
    festival_tag_service.delete(db, fpt_id)
    return {"message": "Festival tag removed"}
