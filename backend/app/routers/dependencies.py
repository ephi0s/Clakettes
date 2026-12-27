"""Helpers y dependencias compartidas de los routers."""

from typing import Type

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.auth import get_user_with_roles, validate_access_token
from app.database import get_db
from app.models.user import User
from app.services.auth_session_service import touch_session

oauth2_scheme_optional = OAuth2PasswordBearer(tokenUrl="/api/users/login", auto_error=False)


def get_or_404(db: Session, model: Type, id: int, label: str = "Resource"):
    """Obtiene ``model`` por id o lanza 404. Sustituye bloques HTTPException repetidos."""
    obj = db.query(model).filter(model.id == id).first()
    if obj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{label} no encontrado")
    return obj


async def get_current_user_optional(
    token: str | None = Depends(oauth2_scheme_optional),
    db: Session = Depends(get_db),
) -> User | None:
    """Devuelve el usuario actual, o None si falta el token o no es válido (sin 401).

    Reutiliza app.auth.validate_access_token para centralizar las reglas de JWT/sesión.
    """
    if not token:
        return None
    result = validate_access_token(db, token)
    if result is None:
        return None
    user_id, session = result

    touch_session(db, session)
    return get_user_with_roles(db, user_id)
