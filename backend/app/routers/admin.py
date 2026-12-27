from fastapi import APIRouter, Query, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import get_current_user
from app.models.user import User
from app.services.user_service import verify_password
from app.services.admin_service import AdminService
from app.services.audit_service import AuditService
from app.schemas.audit_log import AuditLogsPage
from app.rate_limiter import RateLimiter
from app.config import is_testing, settings
from app.routers.permissions import require_admin

router = APIRouter()
admin_service = AdminService()
audit_service = AuditService()
_reset_limiter = RateLimiter()


def _check_reset_rate_limit(user_id: int):
    if is_testing():
        return
    if not _reset_limiter.check(f"reset:{user_id}", 3, 300):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demasiados intentos de restablecimiento. Inténtalo de nuevo en 5 minutos.",
        )


class ResetConfirm(BaseModel):
    confirm: str = ""
    password: str = ""


@router.get("/stats")
async def database_stats(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    require_admin(current_user, db)
    return admin_service.get_stats(db)


@router.get("/tables")
async def list_tables(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    require_admin(current_user, db)
    return admin_service.get_tables(db)


@router.get("/audit-log", response_model=AuditLogsPage)
async def list_audit_log(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    action: str | None = None,
    actor_user_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Registro solo de anexión de acciones sensibles (RGPD art. 5.2). Solo admin."""
    require_admin(current_user, db)
    return audit_service.list_paginated(db, page=page, size=size, action=action, actor_user_id=actor_user_id)


@router.post("/reset")
def reset_database(
    body: ResetConfirm,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin(current_user, db)
    if settings.is_production:
        raise HTTPException(
            status_code=403,
            detail="El restablecimiento de la base de datos está deshabilitado en producción",
        )
    _check_reset_rate_limit(current_user.id)
    if body.confirm != "yes":
        raise HTTPException(status_code=400, detail="Envía confirm=yes para continuar")
    if not verify_password(body.password, current_user.password_hash):
        raise HTTPException(status_code=403, detail="Contraseña inválida: se requiere volver a autenticarse")

    actor_id = current_user.id
    result = admin_service.reset_database(db)
    if not is_testing():
        from app.bootstrap import _run_alembic

        _run_alembic(["stamp", "head"])
    audit_service.log(
        db,
        action="admin.reset_database",
        actor_user_id=actor_id,
        detail={"confirm": "yes"},
    )
    return result
