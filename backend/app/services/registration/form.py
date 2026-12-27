"""Servicio de inscripciones: lógica de negocio de formularios, enlaces e inscripciones a festivales."""

from sqlalchemy.orm import Session
from sqlalchemy import or_
from datetime import datetime, timezone

from app.models.registration import (
    RegistrationForm,
    RegistrationFormSection,
    RegistrationFormSectionRole,
    RegistrationFormSectionTag,
    RegistrationFormLink,
)
from app.schemas.registration import (
    RegistrationFormCreate,
    RegistrationFormUpdate,
    RegistrationFormSectionCreate,
)
from app.services.base_service import BaseService


class RegistrationFormService(BaseService[RegistrationForm, RegistrationFormCreate, RegistrationFormUpdate]):
    def __init__(self):
        super().__init__(RegistrationForm)

    def get_by_festival(self, db: Session, festival_id: int, is_active: bool | None = None) -> list[RegistrationForm]:
        query = db.query(RegistrationForm).filter(RegistrationForm.festival_id == festival_id)
        if is_active is not None:
            query = query.filter(RegistrationForm.is_active == is_active)
        return query.order_by(RegistrationForm.created_at.desc()).all()

    def get_by_festival_paginated(
        self, db: Session, festival_id: int, page: int, size: int, is_active: bool | None = None
    ) -> dict:
        query = db.query(RegistrationForm).filter(RegistrationForm.festival_id == festival_id)
        if is_active is not None:
            query = query.filter(RegistrationForm.is_active == is_active)
        return self.paginate(query.order_by(RegistrationForm.created_at.desc()), page, size)

    def create_with_sections(
        self,
        db: Session,
        obj_in: RegistrationFormCreate,
        sections: list[RegistrationFormSectionCreate] | None = None,
        created_by: int | None = None,
    ) -> RegistrationForm:
        data = obj_in.model_dump()
        if created_by:
            data["created_by"] = created_by
        db_obj = RegistrationForm(**data)

        if sections:
            for section_data in sections:
                section_dict = section_data.model_dump(exclude={"role_ids", "tag_ids"})
                section = RegistrationFormSection(**section_dict)
                for role_id in section_data.role_ids:
                    section.role_assignments.append(RegistrationFormSectionRole(role_id=role_id))
                for tag_id in section_data.tag_ids:
                    section.tag_assignments.append(RegistrationFormSectionTag(tag_id=tag_id))
                db_obj.sections.append(section)

        try:
            db.add(db_obj)
            db.commit()
        except Exception:
            db.rollback()
            raise
        db.refresh(db_obj)
        return db_obj

    def get_public_by_token(self, db: Session, token: str) -> RegistrationForm | None:
        """Obtiene un formulario de inscripción mediante un token de enlace público/único válido."""
        link = (
            db.query(RegistrationFormLink)
            .filter(
                RegistrationFormLink.token == token,
                RegistrationFormLink.is_active,
                or_(
                    RegistrationFormLink.expires_at.is_(None),
                    RegistrationFormLink.expires_at > datetime.now(timezone.utc),
                ),
            )
            .first()
        )
        if not link:
            return None
        form = self.get(db, link.form_id)
        if not form or not form.is_active:
            return None
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        ends_at = form.ends_at
        if ends_at and ends_at.tzinfo is not None:
            ends_at = ends_at.replace(tzinfo=None)
        if ends_at and ends_at < now:
            return None
        starts_at = form.starts_at
        if starts_at and starts_at.tzinfo is not None:
            starts_at = starts_at.replace(tzinfo=None)
        if starts_at and starts_at > now:
            return None
        return form
