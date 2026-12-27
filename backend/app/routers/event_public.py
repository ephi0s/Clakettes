"""Router de gestión de eventos/galas: entradas, asientos, reservas y asistentes."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user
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
from app.routers.permissions import require_festival_admin
from app.routers.dependencies import get_or_404
from app.models.award import Award
from app.models.festival import Festival
from app.models.user import User
from app.models.user_role import UserRoleStatus
from app.schemas.award import AwardCreate, AwardUpdate, AwardResponse, AwardPage, AwardRecipientVerification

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
# Premios
# ===========================


@router.get("/festivals/{festival_id}/awards/", response_model=AwardPage)
def list_festival_awards(
    festival_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    user_id: int | None = None,
    shortfilm_id: int | None = None,
    is_public: bool | None = None,
    eligibility_tag: str | None = None,
    recipient_verified: bool | None = None,
    db: Session = Depends(get_db),
):
    get_or_404(db, Festival, festival_id, "Festival")
    return award_service.get_by_festival_paginated(
        db,
        festival_id,
        page,
        size,
        user_id,
        shortfilm_id,
        is_public,
        eligibility_tag,
        recipient_verified,
    )


@router.post("/festivals/{festival_id}/awards/", response_model=AwardResponse, status_code=201)
def create_award(
    festival_id: int,
    award: AwardCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Festival, festival_id, "Festival")
    require_festival_admin(db, current_user, festival_id)
    return award_service.create(db, award, festival_id=festival_id, created_by=current_user.id)


@router.put("/awards/{award_id}", response_model=AwardResponse)
def update_award(
    award_id: int,
    award: AwardUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, Award, award_id, "Award")
    require_festival_admin(db, current_user, existing.festival_id)
    result = award_service.update_with_verification(db, award_id, award, current_user.id)
    if not result:
        raise HTTPException(status_code=404, detail="Premio no encontrado")
    return result


@router.delete("/awards/{award_id}")
def delete_award(
    award_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, Award, award_id, "Award")
    require_festival_admin(db, current_user, existing.festival_id)
    result = award_service.delete(db, award_id)
    if not result:
        raise HTTPException(status_code=404, detail="Premio no encontrado")
    return {"message": "Award deleted"}


@router.patch("/awards/{award_id}/recipient-verification", response_model=AwardResponse)
def verify_award_recipient(
    award_id: int,
    body: AwardRecipientVerification,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, Award, award_id, "Award")
    require_festival_admin(db, current_user, existing.festival_id)
    return award_service.verify_recipient(db, existing, body.verified, body.notes, current_user.id)


@router.get("/users/{user_id}/awards/", response_model=AwardPage)
def list_user_awards(
    user_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    get_or_404(db, User, user_id, "User")
    return award_service.get_by_user_paginated(db, user_id, page, size, is_public=True)


# ===========================
# Perfil público (por token de alias, sin auth ni ID de usuario)
# ===========================


@router.get("/public/profile/{token}", response_model=dict)
def get_public_profile_by_token(
    token: str,
    db: Session = Depends(get_db),
):

    alias = alias_service.get_by_token(db, token)
    if not alias:
        raise HTTPException(status_code=404, detail="Perfil no encontrado")

    user = alias.user
    festivals_to_show = []

    if alias.visibility_scope == "all_associated":
        all_aliases = alias_service.get_by_user(db, user.id, context="festival")
        festivals_to_show = [a.context_id for a in all_aliases if a.context_id and a.is_public]
    else:
        if alias.context_id:
            festivals_to_show = [alias.context_id]

    awards_data = []
    roles_data = []
    tags_data = []
    festival_names = []

    festivals = {f.id: f for f in festival_service.get_multi_by_ids(db, festivals_to_show)}
    awards_by_festival = {fid: [] for fid in festivals_to_show}
    roles_by_festival = {fid: [] for fid in festivals_to_show}
    tags_by_festival = {fid: [] for fid in festivals_to_show}

    if alias.show_awards:
        for a in award_service.get_by_festivals(db, festivals_to_show, user_id=user.id, is_public=True):
            awards_by_festival[a.festival_id].append(a)
    for r in user_role_service.get_by_user_in_festivals(db, user.id, festivals_to_show, include_hidden=True):
        if r.status == UserRoleStatus.APPROVED.value and not r.is_hidden:
            roles_by_festival[r.festival_id].append(r)
    for t in user_participant_tag_service.get_by_user_in_festivals(db, user.id, festivals_to_show):
        if not t.is_hidden:
            tags_by_festival[t.festival_id].append(t)

    for fid in festivals_to_show:
        f = festivals.get(fid)
        if f:
            festival_names.append({"id": f.id, "name": f.name, "logo_url": f.logo_url})

        for a in awards_by_festival[fid]:
            awards_data.append(
                {
                    "id": a.id,
                    "festival_id": fid,
                    "award_name": a.award_name,
                    "award_category": a.award_category,
                    "position": a.position,
                    "is_winner": a.is_winner,
                    "year": a.year,
                }
            )

        for r in roles_by_festival[fid]:
            role_name = r.role.display_name if r.role else None
            roles_data.append({"id": r.id, "role_id": r.role_id, "role_name": role_name})

        for t in tags_by_festival[fid]:
            tag_name = t.tag.display_name if t.tag else None
            tags_data.append({"id": t.id, "tag_id": t.tag_id, "tag_name": tag_name})

    return {
        "alias": alias.alias,
        "alias_id": alias.id,
        "context": alias.context,
        "context_id": alias.context_id,
        "visibility_scope": alias.visibility_scope,
        "avatar_url": user.avatar_url,
        "bio": user.bio if user.is_public_bio else None,
        "festivals": festival_names,
        "awards": awards_data,
        "roles": roles_data,
        "tags": tags_data,
    }


@router.get("/festivals/{festival_id}/users/{user_id}/profile", response_model=dict)
def get_festival_user_profile(
    festival_id: int,
    user_id: int,
    db: Session = Depends(get_db),
):

    festival = get_or_404(db, Festival, festival_id, "Festival")
    user = get_or_404(db, User, user_id, "User")

    alias = None
    show_awards_alias = False
    festival_alias = alias_service.get_by_user_and_context(db, user_id, "festival", festival_id)
    if festival_alias:
        alias = festival_alias.alias
        show_awards_alias = festival_alias.show_awards

    awards = award_service.get_by_festival(db, festival_id, user_id=user_id, is_public=True)

    roles = user_role_service.get_by_user(db, user_id, festival_id=festival_id, include_hidden=True)
    roles = [r for r in roles if r.status == UserRoleStatus.APPROVED.value and not r.is_hidden]

    tags = user_participant_tag_service.get_by_user(db, user_id, festival_id=festival_id)
    tags = [t for t in tags if not t.is_hidden]

    display_name = alias if alias and festival.allow_alias_display else (user.full_name or user.username)
    awards_data = []
    for a in awards:
        if not alias or show_awards_alias:
            awards_data.append(
                {
                    "id": a.id,
                    "award_name": a.award_name,
                    "award_category": a.award_category,
                    "position": a.position,
                    "is_winner": a.is_winner,
                    "year": a.year,
                }
            )

    return {
        "display_name": display_name,
        "username": user.username,
        "alias": alias,
        "avatar_url": user.avatar_url,
        "bio": user.bio if user.is_public_bio else None,
        "awards": awards_data,
        "roles": [
            {
                "id": r.id,
                "role_id": r.role_id,
                "role_name": r.role.display_name if r.role else None,
            }
            for r in roles
        ],
        "tags": [{"id": t.id, "tag_id": t.tag_id, "tag_name": t.tag.display_name if t.tag else None} for t in tags],
    }
