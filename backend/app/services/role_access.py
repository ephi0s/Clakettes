"""Consultas compartidas para asignaciones de rol con vigencia temporal (UserRole + Role)."""

from datetime import datetime, timezone

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.enums import UserRoleStatus
from app.models.role import Role
from app.models.user_role import UserRole

ACTIVE_STATUSES = (UserRoleStatus.ACTIVE, UserRoleStatus.APPROVED)


def naive_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def role_validity_filters():
    now = naive_now()
    return (
        or_(UserRole.start_date.is_(None), UserRole.start_date <= now),
        or_(UserRole.expires_at.is_(None), UserRole.expires_at > now),
    )


def role_in_window(user_role: UserRole) -> bool:
    now = naive_now()
    start = getattr(user_role, "start_date", None)
    expiry = getattr(user_role, "expires_at", None)
    if start is not None and start.replace(tzinfo=None) > now:
        return False
    if expiry is not None and expiry.replace(tzinfo=None) <= now:
        return False
    return True


def has_active_role(db: Session, user_id: int, role_name: str, festival_id: int | None = None) -> bool:
    query = (
        db.query(UserRole)
        .join(Role, UserRole.role_id == Role.id)
        .filter(
            UserRole.user_id == user_id,
            Role.name == role_name,
            UserRole.status.in_(ACTIVE_STATUSES),
            *role_validity_filters(),
        )
    )
    if festival_id is not None:
        query = query.filter((UserRole.festival_id == festival_id) | (UserRole.festival_id.is_(None)))
    return query.first() is not None


def has_any_active_role(
    db: Session,
    user_id: int,
    role_names,
    festival_id: int | None = None,
) -> bool:
    query = (
        db.query(UserRole)
        .join(Role, UserRole.role_id == Role.id)
        .filter(
            UserRole.user_id == user_id,
            Role.name.in_(list(role_names)),
            UserRole.status.in_(ACTIVE_STATUSES),
            *role_validity_filters(),
        )
    )
    if festival_id is not None:
        query = query.filter((UserRole.festival_id == festival_id) | (UserRole.festival_id.is_(None)))
    return query.first() is not None
