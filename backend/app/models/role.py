"""Modelo Role — roles globales de la plataforma con jerarquía y permisos."""

from sqlalchemy import Column, Integer, String, Text, Boolean, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
from app.enums import RoleScope


class Role(BaseModel):
    """Rol global de la plataforma con nivel jerárquico y permisos.

    Los roles definen qué puede hacer un usuario. Pueden ser:
    - Globales: aplican a todos los festivales (admin, producer, distributor, etc.).
    - De festival: aplican solo dentro de un festival (organizer, jury, etc.).

    Atributos:
        name: Identificador único del rol (p. ej. 'admin', 'organizer', 'jury').
        display_name: Nombre legible para la UI.
        description: Descripción de las responsabilidades del rol.
        scope: Si el rol es global o de festival.
        hierarchy_level: Entero de jerarquía (mayor = más permisos).
        parent_role_id: FK autorreferencial para herencia de rol.
        is_assignable_by_admin: Si los admins pueden asignar este rol.
        requires_approval: Si la asignación requiere aprobación de un rol superior.
        permissions: Cadena JSON con ámbitos de permiso (p. ej. 'festivals:read,users:write').
    """

    __tablename__ = "roles"

    name = Column(String(50), unique=True, nullable=False, index=True)
    display_name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    scope = Column(
        SQLEnum(RoleScope, values_callable=lambda x: [e.value for e in x]), nullable=False, default=RoleScope.FESTIVAL
    )
    hierarchy_level = Column(Integer, default=0)  # Mayor = más permisos
    parent_role_id = Column(Integer, ForeignKey("roles.id"), nullable=True)
    group_id = Column(Integer, ForeignKey("role_groups.id"), nullable=True)  # Grupo/categoría del rol
    is_assignable_by_admin = Column(Boolean, default=True)
    requires_approval = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    permissions = Column(Text, nullable=True)  # Ámbitos de permiso separados por comas

    # Relación autorreferencial para la jerarquía de roles
    parent_role = relationship("Role", remote_side="Role.id", backref="child_roles")
    group = relationship("RoleGroup", backref="roles")

    # Relaciones
    user_roles = relationship("UserRole", back_populates="role")
    festival_roles = relationship("FestivalRole", back_populates="role")
    group_memberships = relationship("RoleGroupMembership", back_populates="role")
    dependencies = relationship(
        "RoleDependency", foreign_keys="RoleDependency.role_id", back_populates="role", cascade="all, delete-orphan"
    )
    depended_by = relationship(
        "RoleDependency", foreign_keys="RoleDependency.depends_on_role_id", back_populates="depends_on_role"
    )
    conflicts = relationship(
        "RoleConflict", foreign_keys="RoleConflict.role_id", back_populates="role", cascade="all, delete-orphan"
    )
    conflicted_by = relationship(
        "RoleConflict", foreign_keys="RoleConflict.conflicts_with_role_id", back_populates="conflicts_with_role"
    )

    def __repr__(self):
        return f"<Role(name='{self.name}', scope='{self.scope.value}', level={self.hierarchy_level})>"


class FestivalRole(BaseModel):
    """Asignación de rol a un festival concreto.

    Permite personalizar qué roles existen en cada festival y su configuración.
    """

    __tablename__ = "festival_roles"

    festival_id = Column(Integer, ForeignKey("festivals.id"), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    is_active = Column(Boolean, default=True)
    custom_permissions = Column(Text, nullable=True)  # Sobrescribe los permisos globales para este festival
    max_assignees = Column(Integer, nullable=True)  # Límite de personas con este rol

    # Relaciones
    festival = relationship("Festival", back_populates="festival_roles")
    role = relationship("Role", back_populates="festival_roles")

    def __repr__(self):
        return f"<FestivalRole(festival_id={self.festival_id}, role_id={self.role_id})>"


class RoleDependency(BaseModel):
    """Relación de prerrequisito entre roles (el rol X requiere el rol Y)."""

    __tablename__ = "role_dependencies"

    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False, index=True)
    depends_on_role_id = Column(Integer, ForeignKey("roles.id"), nullable=False, index=True)
    dependency_type = Column(String(20), default="required")  # required, recommended
    festival_id = Column(Integer, ForeignKey("festivals.id"), nullable=True)  # Null = aplica globalmente
    notes = Column(Text, nullable=True)

    role = relationship("Role", foreign_keys=[role_id], back_populates="dependencies")
    depends_on_role = relationship("Role", foreign_keys=[depends_on_role_id], back_populates="depended_by")
    festival = relationship("Festival", backref="role_dependencies")

    def __repr__(self):
        return (
            f"<RoleDependency(role={self.role_id} depends_on {self.depends_on_role_id}, type='{self.dependency_type}')>"
        )


class RoleConflict(BaseModel):
    """Incompatibilidad entre roles (el rol X entra en conflicto con el rol Y)."""

    __tablename__ = "role_conflicts"

    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False, index=True)
    conflicts_with_role_id = Column(Integer, ForeignKey("roles.id"), nullable=False, index=True)
    conflict_type = Column(String(20), default="exclusive")  # exclusive, restricted
    festival_id = Column(Integer, ForeignKey("festivals.id"), nullable=True)  # Null = aplica globalmente
    notes = Column(Text, nullable=True)

    role = relationship("Role", foreign_keys=[role_id], back_populates="conflicts")
    conflicts_with_role = relationship("Role", foreign_keys=[conflicts_with_role_id], back_populates="conflicted_by")
    festival = relationship("Festival", backref="role_conflicts")

    def __repr__(self):
        return (
            f"<RoleConflict(role={self.role_id} conflicts_with "
            f"{self.conflicts_with_role_id}, type='{self.conflict_type}')>"
        )
