"""Comprobaciones de acceso reutilizables por servicios y routers."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.enums import UserRoleStatus
from app.models.role import Role
from app.models.user import User
from app.models.user_festival import user_festival
from app.models.user_role import UserRole
from app.services.role_access import has_active_role, role_in_window


def role_status_value(status) -> str:
    """Return the stored value of a role status, whether it is an enum or a string."""
    return getattr(status, "value", status)


def has_legacy_role(user: User, role_name: str) -> bool:
    """Check the legacy ``user.role`` column."""
    return (user.role or "").lower() == role_name.lower()


def is_admin(user: User, db: Session | None = None) -> bool:
    """Return True if *user* is an admin (granular UserRole + legacy fallback).

    With *db*, the granular check is done in the database, so it also works when
    ``user.user_roles`` was not eager-loaded. Without *db*, the already-loaded
    relationship is used (no extra query).
    """
    if has_legacy_role(user, "admin"):
        return True
    if db is not None:
        return has_active_role(db, user.id, "admin")
    for ur in user.user_roles:
        role = getattr(ur, "role", None)
        if (
            role
            and role.name == "admin"
            and role_status_value(ur.status)
            in (
                UserRoleStatus.ACTIVE.value,
                UserRoleStatus.APPROVED.value,
            )
            and role_in_window(ur)
        ):
            return True
    return False


def _is_admin(db: Session, user: User) -> bool:
    """Return True if *user* has admin-level permissions."""
    return has_active_role(db, user.id, "admin") or has_legacy_role(user, "admin")


def _is_organizer(db: Session, user: User) -> bool:
    """Return True if *user* has organizer-level permissions."""
    return has_active_role(db, user.id, "organizer") or has_legacy_role(user, "organizer")


def _is_organizer_of_festival(
    db: Session,
    user_id: int,
    festival_id: int,
) -> bool:
    """Check the legacy ``user_festival`` table."""
    row = db.execute(
        select(user_festival).where(
            user_festival.c.user_id == user_id,
            user_festival.c.festival_id == festival_id,
            user_festival.c.role == "organizer",
        )
    ).first()
    if row:
        return True
    # Also check the granular system
    return has_active_role(db, user_id, "organizer", festival_id=festival_id)


def _is_user_in_organizer_festivals(
    db: Session,
    organizer_id: int,
    target_user_id: int,
) -> bool:
    """Check if *target_user* belongs to any festival where *organizer* has rights."""
    org_festivals = (
        db.execute(
            select(user_festival.c.festival_id).where(
                user_festival.c.user_id == organizer_id,
                user_festival.c.role == "organizer",
            )
        )
        .scalars()
        .all()
    )
    if not org_festivals:
        # Also check granular system for any festival roles
        uroles = (
            db.query(UserRole)
            .join(Role, UserRole.role_id == Role.id)
            .filter(
                UserRole.user_id == organizer_id,
                UserRole.status.in_([UserRoleStatus.ACTIVE, UserRoleStatus.APPROVED]),
                UserRole.festival_id.isnot(None),
            )
            .all()
        )
        org_festivals = [ur.festival_id for ur in uroles if ur.festival_id]
    if not org_festivals:
        return False
    member = db.execute(
        select(user_festival).where(
            user_festival.c.user_id == target_user_id,
            user_festival.c.festival_id.in_(org_festivals),
        )
    ).first()
    return member is not None
