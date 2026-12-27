"""Servicio de inscripciones: lógica de negocio de formularios, enlaces e inscripciones a festivales."""

from sqlalchemy.orm import Session
from sqlalchemy import or_
from datetime import datetime, timezone

from app.enums import PaymentStatus
from app.errors import AppError
from app.models.registration import (
    RegistrationForm,
    RegistrationFormSection,
    RegistrationFormSectionRole,
    RegistrationFormSectionTag,
    RegistrationFormLink,
    FestivalRegistration,
    RegistrationSectionSelection,
    RegistrationStatus,
)
from app.schemas.registration import (
    FestivalRegistrationCreate,
    FestivalRegistrationUpdate,
)
from app.services.base_service import BaseService


class FestivalRegistrationService(
    BaseService[FestivalRegistration, FestivalRegistrationCreate, FestivalRegistrationUpdate]
):
    def __init__(self):
        super().__init__(FestivalRegistration)

    def register_user(
        self, db: Session, user_id: int, obj_in: FestivalRegistrationCreate
    ) -> FestivalRegistration | None:
        """Inscribe a un usuario mediante un enlace de formulario."""
        link = (
            db.query(RegistrationFormLink)
            .filter(
                RegistrationFormLink.token == obj_in.link_token,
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

        form = (
            db.query(RegistrationForm)
            .filter(RegistrationForm.id == link.form_id, RegistrationForm.is_active)
            .with_for_update()
            .first()
        )
        if not form:
            return None

        # En enlaces únicos, comprueba que el usuario coincide
        if link.is_unique and link.assigned_user_id and link.assigned_user_id != user_id:
            return None

        # Comprueba el máximo de inscripciones
        if form.max_registrations:
            count = (
                db.query(FestivalRegistration)
                .filter(
                    FestivalRegistration.form_id == form.id,
                    FestivalRegistration.status.in_(
                        [RegistrationStatus.PENDING.value, RegistrationStatus.APPROVED.value]
                    ),
                )
                .count()
            )
            if count >= form.max_registrations:
                return None

        # Crea la inscripción
        reg = FestivalRegistration(
            user_id=user_id,
            festival_id=form.festival_id,
            form_id=form.id,
            link_id=link.id,
            status=RegistrationStatus.PENDING.value,
            payment_status=(PaymentStatus.PENDING.value if (form.fee_amount or 0) > 0 else PaymentStatus.PAID.value),
        )
        db.add(reg)
        db.flush()

        # Procesa selecciones de sección con consultas de validación en lote
        requested_section_ids = {sel.section_id for sel in obj_in.sections}
        section_ids = (
            {
                row[0]
                for row in db.query(RegistrationFormSection.id)
                .filter(
                    RegistrationFormSection.id.in_(requested_section_ids),
                    RegistrationFormSection.form_id == form.id,
                )
                .all()
            }
            if requested_section_ids
            else set()
        )
        requested_role_pairs = {(sel.section_id, sel.role_id) for sel in obj_in.sections if sel.role_id}
        valid_role_pairs = (
            {
                (row.section_id, row.role_id)
                for row in db.query(RegistrationFormSectionRole)
                .filter(
                    RegistrationFormSectionRole.section_id.in_({p[0] for p in requested_role_pairs}),
                    RegistrationFormSectionRole.role_id.in_({p[1] for p in requested_role_pairs}),
                )
                .all()
            }
            if requested_role_pairs
            else set()
        )
        requested_tag_pairs = {
            (sel.section_id, tag_id) for sel in obj_in.sections for tag_id in (sel.additional_tag_ids or [])
        }
        valid_tag_pairs = (
            {
                (row.section_id, row.tag_id)
                for row in db.query(RegistrationFormSectionTag)
                .filter(
                    RegistrationFormSectionTag.section_id.in_({p[0] for p in requested_tag_pairs}),
                    RegistrationFormSectionTag.tag_id.in_({p[1] for p in requested_tag_pairs}),
                )
                .all()
            }
            if requested_tag_pairs
            else set()
        )

        for sel in obj_in.sections:
            if sel.section_id not in section_ids:
                continue
            if sel.role_id and (sel.section_id, sel.role_id) not in valid_role_pairs:
                continue
            valid_tag_ids = {
                tag_id for tag_id in (sel.additional_tag_ids or []) if (sel.section_id, tag_id) in valid_tag_pairs
            }

            selection = RegistrationSectionSelection(
                registration_id=reg.id,
                section_id=sel.section_id,
                role_id=sel.role_id,
                additional_tags=list(valid_tag_ids) if valid_tag_ids else None,
            )
            db.add(selection)

        db.flush()

        # Incrementa el uso del enlace de forma atómica: una petición concurrente falla
        # el UPDATE condicional en lugar de sobreescribir max_uses.
        updated = (
            db.query(RegistrationFormLink)
            .filter(
                RegistrationFormLink.id == link.id,
                RegistrationFormLink.is_active.is_(True),
                or_(
                    RegistrationFormLink.max_uses.is_(None),
                    RegistrationFormLink.use_count < RegistrationFormLink.max_uses,
                ),
                or_(
                    RegistrationFormLink.is_unique.is_(None),
                    RegistrationFormLink.is_unique.is_(False),
                    RegistrationFormLink.use_count == 0,
                ),
            )
            .update({"use_count": RegistrationFormLink.use_count + 1}, synchronize_session=False)
        )
        if not updated:
            db.rollback()
            return None
        db.refresh(link)
        if link.is_unique or (link.max_uses and link.use_count >= link.max_uses):
            link.is_active = False
        db.commit()
        db.refresh(reg)

        return reg

    def get_by_festival(
        self, db: Session, festival_id: int, status: str | None = None, include_hidden: bool = False
    ) -> list[FestivalRegistration]:
        query = db.query(FestivalRegistration).filter(FestivalRegistration.festival_id == festival_id)
        if status:
            query = query.filter(FestivalRegistration.status == status)
        if not include_hidden:
            query = query.filter(~FestivalRegistration.is_hidden)
        return query.order_by(FestivalRegistration.created_at.desc()).all()

    def get_by_festival_paginated(
        self,
        db: Session,
        festival_id: int,
        page: int,
        size: int,
        status: str | None = None,
        include_hidden: bool = False,
    ) -> dict:
        query = db.query(FestivalRegistration).filter(FestivalRegistration.festival_id == festival_id)
        if status:
            query = query.filter(FestivalRegistration.status == status)
        if not include_hidden:
            query = query.filter(~FestivalRegistration.is_hidden)
        return self.paginate(query.order_by(FestivalRegistration.created_at.desc()), page, size)

    def get_by_user(self, db: Session, user_id: int) -> list[FestivalRegistration]:
        return (
            db.query(FestivalRegistration)
            .filter(FestivalRegistration.user_id == user_id)
            .order_by(FestivalRegistration.created_at.desc())
            .all()
        )

    def get_by_user_paginated(self, db: Session, user_id: int, page: int, size: int) -> dict:
        query = db.query(FestivalRegistration).filter(FestivalRegistration.user_id == user_id)
        return self.paginate(query.order_by(FestivalRegistration.created_at.desc()), page, size)

    def get_by_form_paginated(self, db: Session, form_id: int, page: int, size: int, status: str | None = None) -> dict:
        query = db.query(FestivalRegistration).filter(FestivalRegistration.form_id == form_id)
        if status:
            query = query.filter(FestivalRegistration.status == status)
        return self.paginate(query.order_by(FestivalRegistration.created_at.desc()), page, size)

    def approve_registration(self, db: Session, registration_id: int, approved_by: int) -> FestivalRegistration | None:
        reg = (
            db.query(FestivalRegistration).filter(FestivalRegistration.id == registration_id).with_for_update().first()
        )
        if not reg or reg.status != RegistrationStatus.PENDING:
            return None
        if reg.payment_status != PaymentStatus.PAID.value:
            raise AppError(409, "Payment required for this registration", code="payment_required")
        reg.status = RegistrationStatus.APPROVED.value
        reg.approved_by = approved_by
        reg.approved_at = datetime.now(timezone.utc)
        db.flush()

        # Crea automáticamente UserRole y UserParticipantTag según las selecciones
        for sel in reg.selections:
            if sel.role_id:
                from app.models.user_role import UserRole, UserRoleStatus

                existing_role = (
                    db.query(UserRole)
                    .filter(
                        UserRole.user_id == reg.user_id,
                        UserRole.role_id == sel.role_id,
                        UserRole.festival_id == reg.festival_id,
                        UserRole.status == UserRoleStatus.APPROVED.value,
                    )
                    .first()
                )
                if not existing_role:
                    ur = UserRole(
                        user_id=reg.user_id,
                        role_id=sel.role_id,
                        festival_id=reg.festival_id,
                        status=UserRoleStatus.APPROVED.value,
                        assigned_by=approved_by,
                        approved_by=approved_by,
                        approved_at=datetime.now(timezone.utc),
                    )
                    db.add(ur)

            if sel.additional_tags:
                from app.models.user_role import UserParticipantTag

                for tag_id in sel.additional_tags:
                    existing_tag = (
                        db.query(UserParticipantTag)
                        .filter(
                            UserParticipantTag.user_id == reg.user_id,
                            UserParticipantTag.tag_id == tag_id,
                            UserParticipantTag.festival_id == reg.festival_id,
                        )
                        .first()
                    )
                    if not existing_tag:
                        upt = UserParticipantTag(
                            user_id=reg.user_id,
                            tag_id=tag_id,
                            festival_id=reg.festival_id,
                            is_primary=(tag_id == sel.additional_tags[0]),
                            assigned_by=approved_by,
                        )
                        db.add(upt)

        db.commit()
        db.refresh(reg)
        return reg

    def reject_registration(
        self, db: Session, registration_id: int, rejected_by: int, reason: str | None = None
    ) -> FestivalRegistration | None:
        reg = self.get(db, registration_id)
        if not reg or reg.status != RegistrationStatus.PENDING:
            return None
        reg.status = RegistrationStatus.REJECTED.value
        reg.approved_by = rejected_by
        reg.approved_at = datetime.now(timezone.utc)
        if reason:
            reg.notes = (reg.notes or "") + f"\nRejected: {reason}"
        db.commit()
        db.refresh(reg)
        return reg

    def mark_paid(
        self,
        db: Session,
        registration: FestivalRegistration,
        method: str | None = None,
        transaction_id: str | None = None,
    ) -> FestivalRegistration | None:
        """Marca una inscripción como pagada (pago manual/offline registrado por un admin)."""
        if not registration:
            return None
        registration.payment_status = PaymentStatus.PAID.value
        registration.paid_at = datetime.now(timezone.utc)
        if method:
            registration.payment_method = method
        if transaction_id:
            registration.transaction_id = transaction_id
        db.commit()
        db.refresh(registration)
        return registration

    def mark_refunded(self, db: Session, registration: FestivalRegistration) -> FestivalRegistration | None:
        """Marca el pago de una inscripción como reembolsado."""
        if not registration:
            return None
        registration.payment_status = PaymentStatus.REFUNDED.value
        db.commit()
        db.refresh(registration)
        return registration

    def modify_registration(
        self, db: Session, registration_id: int, obj_in: FestivalRegistrationUpdate, modified_by: int
    ) -> FestivalRegistration | None:
        """Permite a la jerarquía superior modificar cualquier inscripción que gestione."""
        reg = self.get(db, registration_id)
        if not reg:
            return None
        update_data = obj_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(reg, field, value)
        reg.assigned_by = modified_by
        db.commit()
        db.refresh(reg)
        return reg

    def get_user_registrations_in_festival(
        self, db: Session, user_id: int, festival_id: int
    ) -> list[FestivalRegistration]:
        """Obtiene todas las inscripciones de un usuario en un festival concreto."""
        return (
            db.query(FestivalRegistration)
            .filter(
                FestivalRegistration.user_id == user_id,
                FestivalRegistration.festival_id == festival_id,
            )
            .all()
        )
