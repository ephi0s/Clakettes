"""Modelo AuditLog — registro solo de anexión de acciones sensibles (RGPD art. 5.2).

Las filas no se borran al eliminar una cuenta para que la trazabilidad
sobreviva al derecho al olvido; después pasan a referenciar identificadores
anonimizados.
"""

from sqlalchemy import Column, Integer, String, Text, ForeignKey
from app.models.base import BaseModel


class AuditLog(BaseModel):
    """Quién hizo qué, a quién, cuándo y desde dónde.

    Acciones (con espacio de nombres por puntos): ``user.erase``, ``user.export``,
    ``user.role.assign``, ``user.role.update``, ``user.role.remove``,
    ``user.tag.assign``, ``user.tag.remove``, ``dav.token.issue``,
    ``dav.token.revoke``.
    """

    __tablename__ = "audit_logs"

    actor_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    action = Column(String(50), nullable=False, index=True)
    target_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    detail = Column(Text, nullable=True)
    ip_address = Column(String(45), nullable=True)
