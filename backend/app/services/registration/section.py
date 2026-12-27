"""Servicio de inscripciones: lógica de negocio de formularios, enlaces e inscripciones a festivales."""

from sqlalchemy.orm import Session

from app.models.registration import (
    RegistrationFormSection,
    RegistrationFormSectionRole,
    RegistrationFormSectionTag,
)
from app.schemas.registration import (
    RegistrationFormSectionCreate,
    RegistrationFormSectionUpdate,
)
from app.services.base_service import BaseService


class RegistrationFormSectionService(
    BaseService[RegistrationFormSection, RegistrationFormSectionCreate, RegistrationFormSectionUpdate]
):
    def __init__(self):
        super().__init__(RegistrationFormSection)

    def create_with_relations(self, db: Session, form_id: int, obj_in: RegistrationFormSectionCreate):
        role_ids = obj_in.role_ids
        tag_ids = obj_in.tag_ids
        section_dict = obj_in.model_dump(exclude={"role_ids", "tag_ids"})
        section_dict["form_id"] = form_id
        db_obj = RegistrationFormSection(**section_dict)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        for role_id in role_ids:
            sr = RegistrationFormSectionRole(section_id=db_obj.id, role_id=role_id)
            db.add(sr)
        for tag_id in tag_ids:
            st = RegistrationFormSectionTag(section_id=db_obj.id, tag_id=tag_id)
            db.add(st)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update_with_relations(self, db: Session, section_id: int, obj_in: RegistrationFormSectionUpdate):
        existing = db.query(RegistrationFormSection).filter(RegistrationFormSection.id == section_id).first()
        if not existing:
            return None
        update_data = obj_in.model_dump(exclude_unset=True, exclude={"role_ids", "tag_ids"})
        for field, value in update_data.items():
            setattr(existing, field, value)
        db.commit()

        if obj_in.role_ids is not None:
            db.query(RegistrationFormSectionRole).filter(RegistrationFormSectionRole.section_id == section_id).delete()
            for role_id in obj_in.role_ids:
                sr = RegistrationFormSectionRole(section_id=section_id, role_id=role_id)
                db.add(sr)
        if obj_in.tag_ids is not None:
            db.query(RegistrationFormSectionTag).filter(RegistrationFormSectionTag.section_id == section_id).delete()
            for tag_id in obj_in.tag_ids:
                st = RegistrationFormSectionTag(section_id=section_id, tag_id=tag_id)
                db.add(st)

        db.commit()
        db.refresh(existing)
        return existing

    def get_by_form(self, db: Session, form_id: int) -> list[RegistrationFormSection]:
        return (
            db.query(RegistrationFormSection)
            .filter(RegistrationFormSection.form_id == form_id)
            .order_by(RegistrationFormSection.sort_order)
            .all()
        )
