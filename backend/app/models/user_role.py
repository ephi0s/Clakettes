"""Modelo UserRole — vincula usuarios con roles, ámbito de festival y flujo de aprobación."""

from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Boolean, Enum as SQLEnum, Text
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
from app.enums import UserRoleStatus, UserRoleVisibility, TagVerificationStatus


class UserRole(BaseModel):
    """Asignación de un rol a un usuario, opcionalmente acotada a un festival.

    Soporta:
    - Roles globales (sin festival_id): admin, producer, distributor, organism, sponsor.
    - Roles de festival: organizer, jury, programmer, technician, volunteer, etc.
    - Flujo completo: proposed → invited → under_review → approved → active/expired.
    - Asignaciones con caducidad.
    - Titular principal en roles compartidos.
    - Control de visibilidad por rol.
    - Trazabilidad de asignación (quién, cuándo y por qué).
    """

    __tablename__ = "user_roles"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False, index=True)
    festival_id = Column(Integer, ForeignKey("festivals.id"), nullable=True, index=True)
    status = Column(
        SQLEnum(UserRoleStatus, values_callable=lambda x: [e.value for e in x]),
        default=UserRoleStatus.PENDING,
        nullable=False,
    )
    visibility = Column(
        SQLEnum(UserRoleVisibility, values_callable=lambda x: [e.value for e in x]),
        default=UserRoleVisibility.PUBLIC,
        nullable=False,
    )
    is_primary = Column(Boolean, default=False)  # Titular principal entre varios
    is_hidden = Column(Boolean, default=False)  # Flag legado de ocultación (se mantiene por compatibilidad)
    assigned_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    start_date = Column(DateTime, nullable=True)  # Cuándo entra en vigor el rol
    expires_at = Column(DateTime, nullable=True)  # Roles con límite temporal
    invitation_note = Column(Text, nullable=True)  # Motivo de la invitación/asignación
    notes = Column(Text, nullable=True)

    # Relaciones
    user = relationship("User", foreign_keys=[user_id], back_populates="user_roles")
    role = relationship("Role", back_populates="user_roles")
    festival = relationship("Festival", back_populates="user_roles")
    assigned_by_user = relationship("User", foreign_keys=[assigned_by], back_populates="assigned_roles")
    approved_by_user = relationship("User", foreign_keys=[approved_by], back_populates="approved_roles")

    def __repr__(self):
        scope = f"festival={self.festival_id}" if self.festival_id else "global"
        return f"<UserRole(user_id={self.user_id}, role_id={self.role_id}, {scope}, status={self.status.value})>"


class UserParticipantTag(BaseModel):
    """Asignación de una etiqueta de participante a un usuario, opcionalmente por festival.

    Una persona puede tener varias etiquetas (dirección, interpretación, sonido, etc.).
    Las etiquetas pueden ser globales (plataforma) o específicas de festival.
    """

    __tablename__ = "user_participant_tags"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    tag_id = Column(Integer, ForeignKey("participant_tags.id"), nullable=False, index=True)
    festival_id = Column(Integer, ForeignKey("festivals.id"), nullable=True, index=True)
    is_primary = Column(Boolean, default=False)
    is_hidden = Column(Boolean, default=False)
    assigned_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    notes = Column(Text, nullable=True)
    verification_status = Column(String(50), nullable=False, default=TagVerificationStatus.UNVERIFIED.value)
    verification_method = Column(String(50), nullable=True)
    verification_notes = Column(Text, nullable=True)
    verification_document_url = Column(String(500), nullable=True)
    verification_requested_at = Column(DateTime, nullable=True)
    verified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    verified_at = Column(DateTime, nullable=True)

    # Relaciones
    user = relationship("User", foreign_keys=[user_id], back_populates="user_participant_tags")
    tag = relationship("ParticipantTag", back_populates="user_tags")
    festival = relationship("Festival", back_populates="user_participant_tags")
    assigned_by_user = relationship("User", foreign_keys=[assigned_by], back_populates="assigned_participant_tags")
    verifier = relationship("User", foreign_keys=[verified_by])

    def __repr__(self):
        scope = f"festival={self.festival_id}" if self.festival_id else "global"
        primary = " (primary)" if self.is_primary else ""
        return f"<UserParticipantTag(user_id={self.user_id}, tag_id={self.tag_id}, {scope}{primary})>"
