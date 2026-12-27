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
    """Devuelve el valor almacenado de un estado de rol, sea enum o cadena."""
    return getattr(status, "value", status)


def has_legacy_role(user: User, role_name: str) -> bool:
    """Comprueba la columna legacy ``user.role``."""
    return (user.role or "").lower() == role_name.lower()


def is_admin(user: User, db: Session | None = None) -> bool:
    """Devuelve True si *user* es admin (UserRole granular + fallback legacy).

    Con *db*, la comprobación granular se hace en base de datos, así que funciona
    también cuando ``user.user_roles`` no se cargó con eager loading. Sin *db*, se
    usa la relación ya cargada (sin consulta extra).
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
    """Devuelve True si *user* tiene permisos de nivel admin."""
    return has_active_role(db, user.id, "admin") or has_legacy_role(user, "admin")


def _is_organizer(db: Session, user: User) -> bool:
    """Devuelve True si *user* tiene permisos de nivel organizador."""
    return has_active_role(db, user.id, "organizer") or has_legacy_role(user, "organizer")


def _is_organizer_of_festival(
    db: Session,
    user_id: int,
    festival_id: int,
) -> bool:
    """Comprueba la tabla legacy ``user_festival``."""
    row = db.execute(
        select(user_festival).where(
            user_festival.c.user_id == user_id,
            user_festival.c.festival_id == festival_id,
            user_festival.c.role == "organizer",
        )
    ).first()
    if row:
        return True
    # También comprueba el sistema granular
    return has_active_role(db, user_id, "organizer", festival_id=festival_id)


def _is_user_in_organizer_festivals(
    db: Session,
    organizer_id: int,
    target_user_id: int,
) -> bool:
    """Comprueba si *target_user* pertenece a algún festival donde *organizer* tiene permisos."""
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
        # También comprueba el sistema granular para cualquier rol de festival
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
