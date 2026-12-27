"""Utilidades de autenticación JWT con soporte de refresh token y sesiones.

Crea y valida access/refresh tokens, gestiona sesiones y expone una dependencia
FastAPI que resuelve el usuario autenticado desde la cabecera Authorization.

- Access token: JWT HS256, TTL corto, con ``type=access``.
- Refresh token: cadena opaca aleatoria, TTL largo, almacenada como hash SHA-256.
- La sesión en BD permite revocación y rotación; los tokens se validan contra sesión.
"""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
import jwt
from sqlalchemy.orm import Session, selectinload
from app.config import settings
from app.database import get_db
from app.models.user import User
from app.models.user_role import UserRole
from app.models.user_session import UserSession
from app.services.auth_session_service import touch_session

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/users/login")

# Configuración de expiración de tokens.
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES
REFRESH_TOKEN_EXPIRE_DAYS = 30

JWT_ALGORITHM = "HS256"


def hash_token(token: str) -> str:
    """Devuelve el hash SHA-256 del token para almacenarlo sin exponer el valor real."""
    return hashlib.sha256(token.encode()).hexdigest()


def is_expired(expires_at: datetime | None) -> bool:
    """Indica si *expires_at* ya pasó (valores naive se interpretan como UTC)."""
    if expires_at is None:
        return False
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return expires_at < datetime.now(timezone.utc)


def get_user_with_roles(db: Session, user_id: int) -> User | None:
    """Carga un usuario con sus roles precargados para comprobaciones de permisos."""
    return (
        db.query(User)
        .options(selectinload(User.user_roles).selectinload(UserRole.role))
        .filter(User.id == user_id)
        .first()
    )


def _generate_token() -> str:
    """Genera una cadena aleatoria criptográficamente segura (48 bytes = 96 hex)."""
    return secrets.token_hex(48)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """Crea un JWT firmado con la carga dada y expiración opcional."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update(
        {
            "exp": expire,
            "type": "access",
            "jti": secrets.token_hex(8),
            "iss": settings.JWT_ISSUER,
            "aud": settings.JWT_AUDIENCE,
        }
    )
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=JWT_ALGORITHM)


def create_refresh_token() -> str:
    """Genera un refresh token opaco (no JWT); se guarda solo su hash."""
    return _generate_token()


def create_session(
    db: Session,
    user_id: int,
    device_name: str = "",
    ip_address: str = "",
    user_agent: str = "",
) -> tuple[UserSession, str, str]:
    """Crea una sesión de usuario y devuelve ``(sesión, access_token, refresh_token)``."""
    access_token = create_access_token(data={"sub": str(user_id), "user_id": user_id})
    refresh_token = create_refresh_token()

    session = UserSession(
        user_id=user_id,
        token_hash=hash_token(access_token),
        refresh_token_hash=hash_token(refresh_token),
        device_name=device_name,
        ip_address=ip_address,
        user_agent=user_agent,
        expires_at=datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session, access_token, refresh_token


def rotate_refresh_token(db: Session, session: UserSession) -> tuple[str, str]:
    """Rota los tokens de una sesión existente y devuelve ``(access, refresh)``."""
    new_access = create_access_token(data={"sub": str(session.user_id), "user_id": session.user_id})
    new_refresh = create_refresh_token()
    session.token_hash = hash_token(new_access)
    session.refresh_token_hash = hash_token(new_refresh)
    session.last_used_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(session)
    return new_access, new_refresh


def revoke_session(db: Session, session: UserSession):
    """Marca la sesión como revocada (logout)."""
    session.revoked_at = datetime.now(timezone.utc)
    session.is_active = False
    db.commit()


def validate_access_token(db: Session, token: str) -> tuple[int, UserSession] | None:
    """Valida un JWT de acceso contra la sesión en BD y devuelve ``(user_id, sesión)``.

    Rechaza tokens no firmados como ``type=access`` y sesiones inactivas,
    revocadas o caducadas. Devuelve ``None`` si la validación falla.
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            issuer=settings.JWT_ISSUER,
            audience=settings.JWT_AUDIENCE,
            options={"require": ["exp", "iss", "aud"]},
        )
        user_id: int | None = payload.get("user_id")
        if user_id is None or payload.get("type") != "access":
            return None
    except jwt.PyJWTError:
        return None

    # Verifica que la sesión siga activa en base de datos.
    token_hash = hash_token(token)
    session = (
        db.query(UserSession)
        .filter(
            UserSession.token_hash == token_hash,
            UserSession.is_active,
            UserSession.revoked_at.is_(None),
        )
        .first()
    )
    if not session:
        return None
    if is_expired(session.expires_at):
        return None
    return user_id, session


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    """Dependencia FastAPI: valida el bearer token y devuelve el usuario o 401."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudieron validar las credenciales",
        headers={"WWW-Authenticate": "Bearer"},
    )
    result = validate_access_token(db, token)
    if result is None:
        raise credentials_exception
    user_id, session = result

    touch_session(db, session)

    user = get_user_with_roles(db, user_id)
    if user is None:
        raise credentials_exception
    return user
