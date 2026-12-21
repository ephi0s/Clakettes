"""Role-based permission helpers for the Clakettes API.

Permission rules (checked in order):
1. Granular UserRole/Role tables (primary)
2. Legacy ``user.role`` field fallback

Permission levels by role name:
- admin:      can edit/delete any entity
- organizer:  can edit own profile + festivals they organize + users in their festivals
- user:       can edit own profile + own short films
- jury:       can edit own profile only

Deletion: only admin and organizer can delete user profiles.
"""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.shortfilm import ShortFilm
from app.models.channel import ChannelMember
from app.models.festival import Festival
from app.services.access_control import (  # noqa: F401  (reexportados)
    _is_admin,
    _is_organizer,
    _is_organizer_of_festival,
    _is_user_in_organizer_festivals,
    has_legacy_role as _has_legacy_role,
    is_admin,
)

# ---------------------------------------------------------------------------
# Granular role helpers (UserRole + Role tables)
# ---------------------------------------------------------------------------


def _has_active_role(
    db: Session,
    user_id: int,
    role_name: str,
    festival_id: int | None = None,
) -> bool:
    """Return True if *user_id* has an active/approved *role_name*."""
    from app.services.role_access import has_active_role

    return has_active_role(db, user_id, role_name, festival_id)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def can_edit_user(db: Session, editor: User, target_user: User) -> bool:
    """Return True if *editor* is allowed to modify *target_user*'s profile."""
    if _is_admin(db, editor):
        return True
    if editor.id == target_user.id:
        return True
    if _is_organizer(db, editor):
        return _is_user_in_organizer_festivals(db, editor.id, target_user.id)
    return False


def can_delete_user(db: Session, deleter: User, target_user: User) -> bool:
    """Return True if *deleter* can delete *target_user*."""
    if _is_admin(db, deleter):
        return True
    if _is_organizer(db, deleter):
        return _is_user_in_organizer_festivals(db, deleter.id, target_user.id)
    return False


def can_edit_festival(db: Session, editor: User, festival: Festival) -> bool:
    """Return True if *editor* can modify *festival*."""
    if _is_admin(db, editor):
        return True
    return _is_organizer_of_festival(db, editor.id, festival.id)


def can_delete_festival(db: Session, deleter: User, festival: Festival) -> bool:
    """Return True if *deleter* can delete *festival*."""
    if _is_admin(db, deleter):
        return True
    return _is_organizer_of_festival(db, deleter.id, festival.id)


def can_edit_shortfilm(db: Session, editor: User, shortfilm: ShortFilm) -> bool:
    """Return True if *editor* can modify *shortfilm*."""
    if _is_admin(db, editor):
        return True
    if editor.id == shortfilm.user_id:
        return True
    return False


def can_delete_shortfilm(db: Session, deleter: User, shortfilm: ShortFilm) -> bool:
    """Return True if *deleter* can delete *shortfilm*."""
    if _is_admin(db, deleter):
        return True
    if deleter.id == shortfilm.user_id:
        return True
    return False


# ---------------------------------------------------------------------------
# Reusable FastAPI dependencies / guards
# ---------------------------------------------------------------------------


def require_admin(user: User, db: Session | None = None) -> None:
    """Raise 403 unless *user* is a global admin."""
    if not is_admin(user, db):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")


def can_manage_festival(db: Session, user: User, festival_id: int | None) -> bool:
    """Return True if *user* is a global admin or an organizer of *festival_id*."""
    if is_admin(user):
        return True
    if festival_id is None:
        return False
    return _is_organizer_of_festival(db, user.id, festival_id)


def require_festival_admin(db: Session, user: User, festival_id: int | None) -> None:
    """Raise 403 unless *user* can manage the festival identified by *festival_id*."""
    if not can_manage_festival(db, user, festival_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not enough permissions")


def can_manage_role_scope(db: Session, user: User, festival_id: int | None) -> bool:
    """Return True if *user* can assign roles in the given scope.

    ``None`` means a global role: only global admins can manage it.
    """
    if festival_id is None:
        return is_admin(user)
    return can_manage_festival(db, user, festival_id)


def require_role_scope_admin(db: Session, user: User, festival_id: int | None) -> None:
    """Raise 403 unless *user* can assign roles in the given scope."""
    if not can_manage_role_scope(db, user, festival_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not enough permissions")


def can_manage_form(db: Session, user: User, form) -> bool:
    """Return True if *user* is the form creator, a global admin, or an organizer of its festival."""
    if is_admin(user):
        return True
    if form.created_by and form.created_by == user.id:
        return True
    if form.festival_id:
        return _is_organizer_of_festival(db, user.id, form.festival_id)
    return False


def require_form_admin(db: Session, user: User, form) -> None:
    """Raise 403 unless *user* can manage the given form."""
    if not can_manage_form(db, user, form):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not enough permissions")


def can_manage_channel(db: Session, user: User, channel) -> bool:
    """Return True if *user* is a global admin, the channel creator, or an admin member."""
    if is_admin(user):
        return True
    if channel.created_by == user.id:
        return True
    membership = (
        db.query(ChannelMember)
        .filter(
            ChannelMember.channel_id == channel.id,
            ChannelMember.user_id == user.id,
            ChannelMember.role == "admin",
            ChannelMember.is_active.is_(True),
        )
        .first()
    )
    return membership is not None


def require_channel_admin(db: Session, user: User, channel) -> None:
    """Raise 403 unless *user* can manage the given channel."""
    if not can_manage_channel(db, user, channel):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not enough permissions")


def is_channel_member(db: Session, user_id: int, channel) -> bool:
    """Return True if *user_id* is an active member of the channel."""
    return (
        db.query(ChannelMember)
        .filter(
            ChannelMember.channel_id == channel.id,
            ChannelMember.user_id == user_id,
            ChannelMember.is_active.is_(True),
        )
        .first()
        is not None
    )


def require_channel_member(db: Session, user: User, channel) -> None:
    """Raise 403 unless *user* is a member, the creator, or a global admin."""
    if is_admin(user):
        return
    if channel.created_by == user.id:
        return
    if is_channel_member(db, user.id, channel):
        return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not a member of this channel")


def require_location_admin(db: Session, user: User, location) -> None:
    """Raise 403 unless *user* is a global admin or the location's creator."""
    if is_admin(user) or location.added_by == user.id:
        return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not enough permissions")
