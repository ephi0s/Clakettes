"""Router for registration forms, links, sections, and festival registrations."""

from fastapi import APIRouter, Query, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user
from app.schemas.registration import (
    RegistrationFormCreate,
    RegistrationFormCreateWithSections,
    RegistrationFormUpdate,
    RegistrationFormResponse,
    RegistrationFormPublicResponse,
    RegistrationFormSectionCreate,
    RegistrationFormSectionUpdate,
    RegistrationFormSectionResponse,
    RegistrationFormLinkCreate,
    RegistrationFormLinkResponse,
    RegistrationFormLinkPage,
    RegistrationFormPage,
    FestivalRegistrationCreate,
    FestivalRegistrationResponse,
    FestivalRegistrationPage,
)
from app.services.registration_service import (
    RegistrationFormService,
    RegistrationFormSectionService,
    RegistrationFormLinkService,
    FestivalRegistrationService,
)
from app.routers.permissions import require_festival_admin
from app.routers.dependencies import get_current_user_optional, get_or_404
from app.models.user import User
from app.models.festival import Festival
from app.models.registration import RegistrationForm, RegistrationFormLink

router = APIRouter()

form_service = RegistrationFormService()
section_service = RegistrationFormSectionService()
link_service = RegistrationFormLinkService()
reg_service = FestivalRegistrationService()


@router.get("/festivals/{festival_id}/registration-forms/", response_model=RegistrationFormPage)
def list_registration_forms(
    festival_id: int,
    is_active: bool | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Festival, festival_id, "Festival")
    return form_service.get_by_festival_paginated(db, festival_id, page, size, is_active)


@router.post("/festivals/{festival_id}/registration-forms/", response_model=RegistrationFormResponse, status_code=201)
def create_registration_form(
    festival_id: int,
    form: RegistrationFormCreateWithSections,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Festival, festival_id, "Festival")
    require_festival_admin(db, current_user, festival_id)
    data = form.model_dump(exclude={"sections"})
    data["festival_id"] = festival_id
    form_create = RegistrationFormCreate(**data)
    sections = [RegistrationFormSectionCreate(form_id=0, **s.model_dump()) for s in form.sections]
    return form_service.create_with_sections(db, form_create, sections, created_by=current_user.id)


@router.get("/festivals/{festival_id}/registration-forms/{form_id}", response_model=RegistrationFormResponse)
def get_registration_form(
    festival_id: int,
    form_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Festival, festival_id, "Festival")
    form = form_service.get(db, form_id)
    if not form or form.festival_id != festival_id:
        raise HTTPException(status_code=404, detail="Formulario no encontrado en este festival")
    return form


@router.get("/registration-forms/{form_id}", response_model=RegistrationFormResponse)
def get_registration_form_by_id(
    form_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Atajo sin ámbito de festival (usado por pantallas de detalle del formulario)."""
    form = get_or_404(db, RegistrationForm, form_id, "Form")
    return form


@router.put("/registration-forms/{form_id}", response_model=RegistrationFormResponse)
def update_registration_form_by_id(
    form_id: int,
    form: RegistrationFormUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Atajo sin ámbito de festival; el admin del festival se resuelve desde el formulario."""
    existing = get_or_404(db, RegistrationForm, form_id, "Form")
    require_festival_admin(db, current_user, existing.festival_id)
    return form_service.update(db, form_id, form)


@router.delete("/registration-forms/{form_id}")
def delete_registration_form_by_id(
    form_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Atajo sin ámbito de festival; el admin del festival se resuelve desde el formulario."""
    existing = get_or_404(db, RegistrationForm, form_id, "Form")
    require_festival_admin(db, current_user, existing.festival_id)
    form_service.delete(db, form_id)
    return {"message": "Registration form deleted"}


@router.get("/registration-forms/{form_id}/registrations/", response_model=FestivalRegistrationPage)
def list_form_registrations(
    form_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Atajo sin ámbito de festival; el admin del festival se resuelve desde el formulario."""
    form = get_or_404(db, RegistrationForm, form_id, "Form")
    require_festival_admin(db, current_user, form.festival_id)
    return reg_service.get_by_form_paginated(db, form_id, page, size, status)


@router.put("/festivals/{festival_id}/registration-forms/{form_id}", response_model=RegistrationFormResponse)
def update_registration_form(
    festival_id: int,
    form_id: int,
    form: RegistrationFormUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Festival, festival_id, "Festival")
    existing = get_or_404(db, RegistrationForm, form_id, "Form")
    if existing.festival_id != festival_id:
        raise HTTPException(status_code=404, detail="Formulario no encontrado en este festival")
    require_festival_admin(db, current_user, festival_id)
    updated = form_service.update(db, form_id, form)
    return updated


@router.delete("/festivals/{festival_id}/registration-forms/{form_id}")
def delete_registration_form(
    festival_id: int,
    form_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Festival, festival_id, "Festival")
    existing = get_or_404(db, RegistrationForm, form_id, "Form")
    if existing.festival_id != festival_id:
        raise HTTPException(status_code=404, detail="Formulario no encontrado en este festival")
    require_festival_admin(db, current_user, festival_id)
    form_service.delete(db, form_id)
    return {"message": "Registration form deleted"}


@router.get("/public/forms/{token}", response_model=RegistrationFormPublicResponse)
def get_public_form_by_token(token: str, db: Session = Depends(get_db)):
    """Accede a un formulario de inscripción mediante token público/único (sin auth)."""
    form = form_service.get_public_by_token(db, token)
    if not form:
        raise HTTPException(status_code=404, detail="Formulario no encontrado o enlace caducado")
    return form


@router.post("/public/forms/{token}/register", response_model=FestivalRegistrationResponse)
def register_via_public_link(
    token: str,
    registration: FestivalRegistrationCreate,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    """Se inscribe en un festival mediante un enlace público/único."""
    if not current_user:
        raise HTTPException(status_code=401, detail="Se requiere autenticación para completar la inscripción")
    registration.link_token = token
    result = reg_service.register_user(db, current_user.id, registration)
    if not result:
        raise HTTPException(
            status_code=400,
            detail="No se pudo completar la inscripción. El enlace puede ser inválido o haber caducado.",
        )
    return result


@router.get("/festivals/{festival_id}/registration-forms/{form_id}/links/", response_model=RegistrationFormLinkPage)
def list_registration_form_links(
    festival_id: int,
    form_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    is_active: bool | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Festival, festival_id, "Festival")
    require_festival_admin(db, current_user, festival_id)
    get_or_404(db, RegistrationForm, form_id, "Form")
    return link_service.get_by_form_paginated(db, form_id, page, size, is_active)


@router.post(
    "/festivals/{festival_id}/registration-forms/{form_id}/links/",
    response_model=RegistrationFormLinkResponse,
    status_code=201,
)
def generate_registration_link(
    festival_id: int,
    form_id: int,
    link: RegistrationFormLinkCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Festival, festival_id, "Festival")
    require_festival_admin(db, current_user, festival_id)
    get_or_404(db, RegistrationForm, form_id, "Form")
    data = link.model_dump()
    data["form_id"] = form_id
    link_create = RegistrationFormLinkCreate(**data)
    return link_service.generate_link(db, link_create)


@router.delete("/festivals/{festival_id}/registration-forms/{form_id}/links/{link_id}")
def delete_registration_form_link(
    festival_id: int,
    form_id: int,
    link_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Festival, festival_id, "Festival")
    require_festival_admin(db, current_user, festival_id)
    _get_link_or_404(db, form_id, link_id)
    link_service.delete(db, link_id)
    return {"message": "Link deleted"}


@router.post(
    "/festivals/{festival_id}/registration-forms/{form_id}/links/{link_id}/regenerate",
    response_model=RegistrationFormLinkResponse,
)
def regenerate_registration_form_link(
    festival_id: int,
    form_id: int,
    link_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_or_404(db, Festival, festival_id, "Festival")
    require_festival_admin(db, current_user, festival_id)
    link = _get_link_or_404(db, form_id, link_id)
    return link_service.regenerate(db, link)


def _get_link_or_404(db, form_id: int, link_id: int):
    link = link_service.get(db, link_id)
    if not link or link.form_id != form_id:
        raise HTTPException(status_code=404, detail="Enlace no encontrado")
    return link


@router.get("/registration-forms/{form_id}/links/", response_model=RegistrationFormLinkPage)
def list_registration_form_links_by_form(
    form_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    is_active: bool | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Atajo sin ámbito de festival; el admin del festival se resuelve desde el formulario."""
    form = get_or_404(db, RegistrationForm, form_id, "Form")
    require_festival_admin(db, current_user, form.festival_id)
    return link_service.get_by_form_paginated(db, form_id, page, size, is_active)


@router.post(
    "/registration-forms/{form_id}/links/",
    response_model=RegistrationFormLinkResponse,
    status_code=201,
)
def generate_registration_link_by_form(
    form_id: int,
    link: RegistrationFormLinkCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Atajo sin ámbito de festival; el admin del festival se resuelve desde el formulario."""
    form = get_or_404(db, RegistrationForm, form_id, "Form")
    require_festival_admin(db, current_user, form.festival_id)
    data = link.model_dump()
    data["form_id"] = form_id
    return link_service.generate_link(db, RegistrationFormLinkCreate(**data))


@router.delete("/registration-form-links/{link_id}")
def delete_registration_form_link_by_id(
    link_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Atajo sin ámbito de festival; el admin del festival se resuelve desde el formulario del enlace."""
    link = get_or_404(db, RegistrationFormLink, link_id, "Link")
    form = get_or_404(db, RegistrationForm, link.form_id, "Form")
    require_festival_admin(db, current_user, form.festival_id)
    link_service.delete(db, link_id)
    return {"message": "Link deleted"}


@router.post("/registration-form-links/{link_id}/regenerate", response_model=RegistrationFormLinkResponse)
def regenerate_registration_form_link_by_id(
    link_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Atajo sin ámbito de festival; el admin del festival se resuelve desde el formulario del enlace."""
    link = get_or_404(db, RegistrationFormLink, link_id, "Link")
    form = get_or_404(db, RegistrationForm, link.form_id, "Form")
    require_festival_admin(db, current_user, form.festival_id)
    return link_service.regenerate(db, link)


@router.post("/registration-forms/{form_id}/sections/", response_model=RegistrationFormSectionResponse, status_code=201)
def create_registration_form_section(
    form_id: int,
    section: RegistrationFormSectionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    form = get_or_404(db, RegistrationForm, form_id, "Form")
    require_festival_admin(db, current_user, form.festival_id)
    return section_service.create_with_relations(db, form_id, section)


@router.put("/registration-forms/{form_id}/sections/{section_id}", response_model=RegistrationFormSectionResponse)
def update_registration_form_section(
    form_id: int,
    section_id: int,
    section: RegistrationFormSectionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    form = get_or_404(db, RegistrationForm, form_id, "Form")
    existing = section_service.get(db, section_id)
    if not existing or existing.form_id != form_id:
        raise HTTPException(status_code=404, detail="Sección no encontrada en el formulario")
    require_festival_admin(db, current_user, form.festival_id)
    updated = section_service.update_with_relations(db, section_id, section)
    return updated


@router.delete("/registration-forms/{form_id}/sections/{section_id}")
def delete_registration_form_section(
    form_id: int,
    section_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    form = get_or_404(db, RegistrationForm, form_id, "Form")
    existing = section_service.get(db, section_id)
    if not existing or existing.form_id != form_id:
        raise HTTPException(status_code=404, detail="Sección no encontrada en el formulario")
    require_festival_admin(db, current_user, form.festival_id)
    section_service.delete(db, section_id)
    return {"message": "Section deleted"}
