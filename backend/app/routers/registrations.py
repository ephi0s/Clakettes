"""Router for registration forms, links, sections, and festival registrations."""

from fastapi import APIRouter, Query, Depends, HTTPException
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user
from app.schemas.registration import (
    FestivalRegistrationUpdate,
    FestivalRegistrationResponse,
    FestivalRegistrationPage,
    PaymentUpdate,
)
from app.services.registration_service import (
    FestivalRegistrationService,
)
from app.services.export_service import (
    export_registrations_csv,
    export_registrations_pdf,
    load_festival_for_export,
)
from app.routers.permissions import is_admin, require_festival_admin
from app.routers.dependencies import get_or_404
from app.models.user import User
from app.models.festival import Festival
from app.models.registration import FestivalRegistration


router = APIRouter()

reg_service = FestivalRegistrationService()


@router.get("/festivals/{festival_id}/registrations/", response_model=FestivalRegistrationPage)
def list_festival_registrations(
    festival_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status: str | None = None,
    include_hidden: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Festival, festival_id, "Festival")
    require_festival_admin(db, current_user, festival_id)
    return reg_service.get_by_festival_paginated(db, festival_id, page, size, status, include_hidden)


@router.get("/festivals/{festival_id}/registrations/export/csv")
def export_festival_registrations_csv(
    festival_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    festival = load_festival_for_export(db, festival_id)
    if festival is None:
        raise HTTPException(status_code=404, detail="Festival no encontrado")
    require_festival_admin(db, current_user, festival_id)
    csv_buffer = export_registrations_csv(festival)
    return StreamingResponse(
        iter([csv_buffer.getvalue().encode("utf-8-sig")]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=registrations.csv"},
    )


@router.get("/festivals/{festival_id}/registrations/export/pdf")
def export_festival_registrations_pdf(
    festival_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    festival = load_festival_for_export(db, festival_id)
    if festival is None:
        raise HTTPException(status_code=404, detail="Festival no encontrado")
    require_festival_admin(db, current_user, festival_id)
    pdf_bytes = export_registrations_pdf(festival)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=registrations.pdf"},
    )


@router.get("/users/{user_id}/registrations/", response_model=FestivalRegistrationPage)
def list_user_registrations(
    user_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, User, user_id, "User")
    if user_id != current_user.id and not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Permisos insuficientes")
    return reg_service.get_by_user_paginated(db, user_id, page, size)


@router.put("/registrations/{registration_id}", response_model=FestivalRegistrationResponse)
def modify_registration(
    registration_id: int,
    reg: FestivalRegistrationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Permite a la jerarquía superior modificar cualquier inscripción que gestione."""
    existing = get_or_404(db, FestivalRegistration, registration_id, "Registration")
    require_festival_admin(db, current_user, existing.festival_id)
    result = reg_service.modify_registration(db, registration_id, reg, modified_by=current_user.id)
    if not result:
        raise HTTPException(status_code=404, detail="Inscripción no encontrada")
    return result


@router.post("/registrations/{registration_id}/approve", response_model=FestivalRegistrationResponse)
def approve_registration(
    registration_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, FestivalRegistration, registration_id, "Registration")
    require_festival_admin(db, current_user, existing.festival_id)
    result = reg_service.approve_registration(db, registration_id, approved_by=current_user.id)
    if not result:
        raise HTTPException(
            status_code=400,
            detail="No se pudo aprobar. Es posible que la inscripción no esté pendiente.",
        )
    return result


@router.post("/registrations/{registration_id}/reject", response_model=FestivalRegistrationResponse)
def reject_registration(
    registration_id: int,
    reason: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, FestivalRegistration, registration_id, "Registration")
    require_festival_admin(db, current_user, existing.festival_id)
    result = reg_service.reject_registration(db, registration_id, rejected_by=current_user.id, reason=reason)
    if not result:
        raise HTTPException(
            status_code=400,
            detail="No se pudo rechazar. Es posible que la inscripción no esté pendiente.",
        )
    return result


@router.post("/registrations/{registration_id}/payment/mark-paid", response_model=FestivalRegistrationResponse)
def mark_registration_paid(
    registration_id: int,
    payment: PaymentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, FestivalRegistration, registration_id, "Registration")
    require_festival_admin(db, current_user, existing.festival_id)
    result = reg_service.mark_paid(db, existing, method=payment.method, transaction_id=payment.transaction_id)
    if not result:
        raise HTTPException(status_code=404, detail="Inscripción no encontrada")
    return result


@router.post("/registrations/{registration_id}/payment/mark-refunded", response_model=FestivalRegistrationResponse)
def mark_registration_refunded(
    registration_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, FestivalRegistration, registration_id, "Registration")
    require_festival_admin(db, current_user, existing.festival_id)
    result = reg_service.mark_refunded(db, existing)
    if not result:
        raise HTTPException(status_code=404, detail="Inscripción no encontrada")
    return result


@router.delete("/registrations/{registration_id}")
def cancel_registration(
    registration_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = get_or_404(db, FestivalRegistration, registration_id, "Registration")
    if existing.user_id != current_user.id and not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Permisos insuficientes")
    reg_service.delete(db, registration_id)
    return {"message": "Registration cancelled"}
