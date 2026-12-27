"""Helpers de permisos basados en rol para la API de Clakettes.

Reglas de permiso (en orden):
1. Tablas granulares UserRole/Role (principal)
2. Fallback al campo legado ``user.role``

Niveles por nombre de rol:
- admin:      puede editar/borrar cualquier entidad
- organizer:  puede editar su perfil + festivales que organiza + usuarios de sus festivales
- user:       puede editar su perfil + sus propios cortometrajes
- jury:       solo puede editar su perfil

Borrado: solo admin y organizer pueden borrar perfiles de usuario.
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
# Helpers de roles granulares (tablas UserRole + Role)
# ---------------------------------------------------------------------------


def _has_active_role(
    db: Session,
    user_id: int,
    role_name: str,
    festival_id: int | None = None,
) -> bool:
    """Indica si *user_id* tiene *role_name* activo/aprobado."""
    from app.services.role_access import has_active_role

    return has_active_role(db, user_id, role_name, festival_id)


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------


def can_edit_user(db: Session, editor: User, target_user: User) -> bool:
    """Indica si *editor* puede modificar el perfil de *target_user*."""
    if _is_admin(db, editor):
        return True
    if editor.id == target_user.id:
        return True
    if _is_organizer(db, editor):
        return _is_user_in_organizer_festivals(db, editor.id, target_user.id)
    return False


def can_delete_user(db: Session, deleter: User, target_user: User) -> bool:
    """Devuelve True si *deleter* puede borrar *target_user*."""
    if _is_admin(db, deleter):
        return True
    if _is_organizer(db, deleter):
        return _is_user_in_organizer_festivals(db, deleter.id, target_user.id)
    return False


def can_edit_festival(db: Session, editor: User, festival: Festival) -> bool:
    """Devuelve True si *editor* puede modificar *festival*."""
    if _is_admin(db, editor):
        return True
    return _is_organizer_of_festival(db, editor.id, festival.id)


def can_delete_festival(db: Session, deleter: User, festival: Festival) -> bool:
    """Devuelve True si *deleter* puede borrar *festival*."""
    if _is_admin(db, deleter):
        return True
    return _is_organizer_of_festival(db, deleter.id, festival.id)


def can_edit_shortfilm(db: Session, editor: User, shortfilm: ShortFilm) -> bool:
    """Devuelve True si *editor* puede modificar *shortfilm*."""
    if _is_admin(db, editor):
        return True
    if editor.id == shortfilm.user_id:
        return True
    return False


def can_delete_shortfilm(db: Session, deleter: User, shortfilm: ShortFilm) -> bool:
    """Devuelve True si *deleter* puede borrar *shortfilm*."""
    if _is_admin(db, deleter):
        return True
    if deleter.id == shortfilm.user_id:
        return True
    return False


# ---------------------------------------------------------------------------
# Dependencias/guardas reutilizables de FastAPI
# ---------------------------------------------------------------------------


def require_admin(user: User, db: Session | None = None) -> None:
    """Lanza 403 salvo que *user* sea admin global."""
    if not is_admin(user, db):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Solo administradores")


def can_manage_festival(db: Session, user: User, festival_id: int | None) -> bool:
    """Devuelve True si *user* es admin global u organizador de *festival_id*."""
    if is_admin(user):
        return True
    if festival_id is None:
        return False
    return _is_organizer_of_festival(db, user.id, festival_id)


def require_festival_admin(db: Session, user: User, festival_id: int | None) -> None:
    """Lanza 403 salvo que *user* pueda gestionar el festival *festival_id*."""
    if not can_manage_festival(db, user, festival_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permisos insuficientes")


def can_manage_role_scope(db: Session, user: User, festival_id: int | None) -> bool:
    """Devuelve True si *user* puede asignar roles en el ámbito dado.

    ``None`` means a global role: only global admins can manage it.
    """
    if festival_id is None:
        return is_admin(user)
    return can_manage_festival(db, user, festival_id)


def require_role_scope_admin(db: Session, user: User, festival_id: int | None) -> None:
    """Lanza 403 salvo que *user* pueda asignar roles en el ámbito dado."""
    if not can_manage_role_scope(db, user, festival_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permisos insuficientes")


def can_manage_form(db: Session, user: User, form) -> bool:
    """Devuelve True si *user* es creador del formulario, admin global u organizador de su festival."""
    if is_admin(user):
        return True
    if form.created_by and form.created_by == user.id:
        return True
    if form.festival_id:
        return _is_organizer_of_festival(db, user.id, form.festival_id)
    return False


def require_form_admin(db: Session, user: User, form) -> None:
    """Lanza 403 salvo que *user* pueda gestionar el formulario dado."""
    if not can_manage_form(db, user, form):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permisos insuficientes")


def can_manage_channel(db: Session, user: User, channel) -> bool:
    """Devuelve True si *user* es admin global, creador del canal o miembro admin."""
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
    """Lanza 403 salvo que *user* pueda gestionar el canal dado."""
    if not can_manage_channel(db, user, channel):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permisos insuficientes")


def is_channel_member(db: Session, user_id: int, channel) -> bool:
    """Devuelve True si *user_id* es miembro activo del canal."""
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
    """Lanza 403 salvo que *user* sea miembro, creador o admin global."""
    if is_admin(user):
        return
    if channel.created_by == user.id:
        return
    if is_channel_member(db, user.id, channel):
        return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No eres miembro de este canal")


def require_location_admin(db: Session, user: User, location) -> None:
    """Lanza 403 salvo que *user* sea admin global o creador de la localización."""
    if is_admin(user) or location.added_by == user.id:
        return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permisos insuficientes")
