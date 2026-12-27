"""Servicio de inscripciones: lógica de negocio de formularios, enlaces e inscripciones a festivales."""

import uuid

from sqlalchemy.orm import Session
from sqlalchemy import or_
from datetime import datetime, timezone

from app.models.registration import (
    RegistrationFormLink,
)
from app.schemas.registration import (
    RegistrationFormLinkCreate,
)
from app.services.base_service import BaseService


class RegistrationFormLinkService(
    BaseService[RegistrationFormLink, RegistrationFormLinkCreate, RegistrationFormLinkCreate]
):
    def __init__(self):
        super().__init__(RegistrationFormLink)

    def generate_link(self, db: Session, obj_in: RegistrationFormLinkCreate) -> RegistrationFormLink:
        token = uuid.uuid4().hex
        data = obj_in.model_dump()
        data["token"] = token
        db_obj = RegistrationFormLink(**data)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def regenerate(self, db: Session, link: RegistrationFormLink) -> RegistrationFormLink:
        """Emite un token nuevo para *link* y reinicia sus contadores de uso."""
        link.token = uuid.uuid4().hex
        link.use_count = 0
        link.is_active = True
        db.commit()
        db.refresh(link)
        return link

    def consume_link(self, db: Session, token: str) -> RegistrationFormLink | None:
        """Marca un enlace como usado (para enlaces únicos)."""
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

        link.use_count += 1
        if link.is_unique or (link.max_uses and link.use_count >= link.max_uses):
            link.is_active = False

        db.commit()
        db.refresh(link)
        return link

    def get_by_form(self, db: Session, form_id: int, is_active: bool | None = None) -> list[RegistrationFormLink]:
        query = db.query(RegistrationFormLink).filter(RegistrationFormLink.form_id == form_id)
        if is_active is not None:
            query = query.filter(RegistrationFormLink.is_active == is_active)
        return query.all()

    def get_by_form_paginated(
        self, db: Session, form_id: int, page: int, size: int, is_active: bool | None = None
    ) -> dict:
        query = db.query(RegistrationFormLink).filter(RegistrationFormLink.form_id == form_id)
        if is_active is not None:
            query = query.filter(RegistrationFormLink.is_active == is_active)
        return self.paginate(query, page, size)
