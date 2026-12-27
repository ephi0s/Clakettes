from fastapi import APIRouter, Query, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.user_session import (
    TokenRefreshRequest,
    TokenRefreshResponse,
    UserSessionResponse,
    UserSessionPage,
)
from app.auth import (
    rotate_refresh_token,
    get_current_user,
    hash_token,
    is_expired,
    oauth2_scheme,
)
from app.models.user import User
from app.services.auth_session_service import AuthSessionService
from app.rate_limiter import RateLimiter
from app.config import is_testing
from app.http_utils import client_ip

router = APIRouter()
auth_session_service = AuthSessionService()
_refresh_limiter = RateLimiter()


def _check_refresh_rate_limit(request: Request) -> None:
    if is_testing():
        return
    ip = client_ip(request)
    if not _refresh_limiter.check(f"refresh:{ip}", 20, 60):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Demasiadas solicitudes")


@router.post("/refresh", response_model=TokenRefreshResponse)
def refresh_token(request: Request, body: TokenRefreshRequest, db: Session = Depends(get_db)):
    _check_refresh_rate_limit(request)
    refresh_hash = hash_token(body.refresh_token)
    session = auth_session_service.get_by_refresh_token_hash(db, refresh_hash)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de actualización inválido o caducado",
        )
    if is_expired(session.expires_at):
        auth_session_service.revoke_session(db, session.id)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El token de actualización ha caducado",
        )
    new_access, new_refresh = rotate_refresh_token(db, session)
    return TokenRefreshResponse(access_token=new_access, refresh_token=new_refresh)


@router.get("/sessions", response_model=UserSessionPage)
def list_sessions(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = auth_session_service.get_user_sessions_paginated(db, current_user.id, page, size)
    current_hash = hash_token(token)
    items = []
    for s in result["items"]:
        item = UserSessionResponse.model_validate(s)
        item.is_current = s.token_hash == current_hash
        items.append(item)
    return UserSessionPage(
        items=items,
        total=result["total"],
        pages=result["pages"],
    )


@router.delete("/sessions/{session_id}", status_code=204)
def revoke_user_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = auth_session_service.get(db, session_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Sesión no encontrada")
    auth_session_service.revoke_session(db, session_id)


@router.post("/sessions/revoke-all", status_code=204)
def revoke_all_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    auth_session_service.revoke_all_user_sessions(db, current_user.id)
