"""Modelo UserAlias — nombres o alias distintos por contexto."""

from sqlalchemy import Column, Integer, String, ForeignKey, Boolean, Text, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
from app.enums import AliasContext, AliasVisibility


class UserAlias(BaseModel):
    """Nombre alternativo de un usuario en un contexto concreto.

    Un usuario puede usar nombres distintos según el contexto:
    - Nombre real en el perfil público
    - Seudónimo en créditos de película
    - Apodo en el chat
    - Nombre específico para un festival
    """

    __tablename__ = "user_aliases"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    alias = Column(String(200), nullable=False)
    context = Column(
        SQLEnum(AliasContext, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=AliasContext.GLOBAL,
    )
    context_id = Column(Integer, nullable=True, index=True)  # ID de festival, cortometraje, etc.
    is_primary = Column(Boolean, default=False)  # Alias principal para este contexto
    is_public = Column(Boolean, default=True)  # Visible para otros
    show_awards = Column(Boolean, default=False)  # Si se muestran premios vinculados a este contexto
    profile_token = Column(String(64), nullable=True, unique=True, index=True)  # Token único de URL para perfil parcial
    visibility_scope = Column(
        SQLEnum(AliasVisibility, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=AliasVisibility.FESTIVAL_ONLY,
    )  # Qué festivales se muestran
    notes = Column(Text, nullable=True)  # Notas internas sobre por qué existe este alias

    # Relaciones
    user = relationship("User", back_populates="aliases")

    def __repr__(self):
        ctx = f"{self.context.value}"
        if self.context_id:
            ctx += f":{self.context_id}"
        return f"<UserAlias(user_id={self.user_id}, alias='{self.alias}', context={ctx})>"
