from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.errors import AppError
from app.database import get_db
from app.models.user import User
from app.routers.permissions import require_admin
from app.services.portability_service import PortabilityService

router = APIRouter(prefix="/api/federation/portability", tags=["federation-portability"])
service = PortabilityService()


def _admin_user(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    require_admin(current_user, db)
    return current_user


class BundleIn(BaseModel):
    bundle_version: str
    created_at: str | None = None
    origin_domain: str | None = None
    payload: dict
    signature: str
    checksum: str


@router.post("/bundles")
def create_bundle(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return service.create_bundle(db, current_user)


@router.post("/imports")
def import_bundle(
    bundle: BundleIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return service.import_bundle(db, bundle.model_dump())
    except ValueError:
        raise AppError(
            status.HTTP_400_BAD_REQUEST,
            "Paquete no válido: falló la comprobación de integridad",
            code="invalid_bundle",
        )
    except PermissionError:
        raise AppError(status.HTTP_403_FORBIDDEN, "Nodo de origen no permitido", code="origin_not_allowed")


@router.post("/festivals/{festival_id}/migrate")
def migrate_festival(
    festival_id: int,
    target_domain: str = Query(...),
    new_owner_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(_admin_user),
):
    try:
        return service.migrate_festival(db, festival_id, target_domain, new_owner_id)
    except LookupError as exc:
        raise AppError(status.HTTP_404_NOT_FOUND, str(exc), code="not_found")
    except ValueError as exc:
        raise AppError(status.HTTP_400_BAD_REQUEST, str(exc), code="bad_request")


@router.post("/users/{user_ref}/migrate")
def migrate_user(
    user_ref: str,
    target_domain: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(_admin_user),
):
    try:
        return service.migrate_user(db, user_ref, target_domain)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.get("/redirects/{old_ref}")
def get_redirect(old_ref: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    redirect = service.get_redirect(db, old_ref)
    if redirect is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Redirección no encontrada")
    return redirect
