from sqlalchemy.orm import Session
from sqlalchemy import func
from app.errors import AppError
from app.models.channel import Channel, ChannelMember
from app.schemas.channel import ChannelCreate, ChannelUpdate
from .base_service import BaseService


class ChannelService(BaseService[Channel, ChannelCreate, ChannelUpdate]):
    """CRUD y gestión de membresías de canales y salas privadas."""

    def __init__(self):
        super().__init__(Channel)

    # -- Channel CRUD -----------------------------------------------------------

    def create_channel(self, db: Session, obj_in: ChannelCreate, created_by: int) -> Channel:
        """Crea un canal y añade automáticamente al creador como admin."""
        channel = Channel(
            name=obj_in.name,
            description=obj_in.description,
            channel_type=obj_in.channel_type,
            max_members=obj_in.max_members or (20 if obj_in.channel_type == "private" else None),
            created_by=created_by,
            festival_id=obj_in.festival_id,
            event_id=obj_in.event_id,
        )
        db.add(channel)
        db.flush()

        # El creador queda automáticamente como admin
        member = ChannelMember(
            channel_id=channel.id,
            user_id=created_by,
            role="admin",
        )
        db.add(member)
        db.commit()
        db.refresh(channel)
        return channel

    def get_channels_for_user(self, db: Session, user_id: int, page: int = 1, size: int = 20):
        """Lista los canales de los que el usuario es miembro."""
        query = (
            db.query(Channel)
            .join(ChannelMember)
            .filter(
                ChannelMember.user_id == user_id,
                ChannelMember.is_active,
                Channel.is_active,
            )
            .order_by(Channel.created_at.desc())
        )
        return self.paginate(query, page, size)

    def get_public_channels(self, db: Session, page: int = 1, size: int = 20):
        """Lista todos los canales comunitarios activos."""
        query = (
            db.query(Channel)
            .filter(
                Channel.channel_type == "community",
                Channel.is_active,
            )
            .order_by(Channel.created_at.desc())
        )
        return self.paginate(query, page, size)

    def get_member_count(self, db: Session, channel_id: int) -> int:
        """Devuelve el número de miembros activos en un canal."""
        return (
            db.query(func.count(ChannelMember.id))
            .filter(
                ChannelMember.channel_id == channel_id,
                ChannelMember.is_active,
            )
            .scalar()
            or 0
        )

    # -- Membership -------------------------------------------------------------

    def add_member(self, db: Session, channel_id: int, user_id: int, role: str = "member") -> ChannelMember:
        """Añade un usuario a un canal. Lanza 400 si el canal está lleno (salas privadas)."""
        channel = self.get(db, channel_id)
        if not channel:
            raise AppError(404, "Canal no encontrado", code="channel_not_found")

        # Comprueba si ya es miembro
        existing = (
            db.query(ChannelMember)
            .filter(
                ChannelMember.channel_id == channel_id,
                ChannelMember.user_id == user_id,
            )
            .first()
        )
        if existing:
            if existing.is_active:
                raise AppError(400, "El usuario ya es miembro", code="already_member")
            existing.is_active = True
            existing.role = role
            db.commit()
            db.refresh(existing)
            return existing

        # Aplica max_members en salas privadas
        if channel.max_members is not None:
            count = self.get_member_count(db, channel_id)
            if count >= channel.max_members:
                raise AppError(400, f"El canal está lleno (máx. {channel.max_members} miembros)", code="channel_full")

        member = ChannelMember(
            channel_id=channel_id,
            user_id=user_id,
            role=role,
        )
        db.add(member)
        db.commit()
        db.refresh(member)
        return member

    def remove_member(self, db: Session, channel_id: int, user_id: int) -> None:
        """Borrado lógico de una membresía de canal."""
        member = (
            db.query(ChannelMember)
            .filter(
                ChannelMember.channel_id == channel_id,
                ChannelMember.user_id == user_id,
                ChannelMember.is_active,
            )
            .first()
        )
        if not member:
            raise AppError(404, "Membresía no encontrada", code="membership_not_found")
        member.is_active = False
        db.commit()

    def get_members(self, db: Session, channel_id: int) -> list[ChannelMember]:
        """Lista los miembros activos de un canal."""
        return (
            db.query(ChannelMember)
            .filter(
                ChannelMember.channel_id == channel_id,
                ChannelMember.is_active,
            )
            .order_by(ChannelMember.id)
            .all()
        )

    def soft_delete(self, db: Session, channel_id: int) -> Channel | None:
        channel = self.get(db, channel_id)
        if not channel:
            return None
        channel.is_active = False
        db.commit()
        db.refresh(channel)
        return channel

    def get_member_role(self, db: Session, channel_id: int, user_id: int) -> str | None:
        """Devuelve el rol de un usuario en un canal, o None si no es miembro."""
        member = (
            db.query(ChannelMember)
            .filter(
                ChannelMember.channel_id == channel_id,
                ChannelMember.user_id == user_id,
                ChannelMember.is_active,
            )
            .first()
        )
        return member.role if member else None

    def update_member_role(self, db: Session, channel_id: int, user_id: int, role: str) -> ChannelMember:
        """Cambia el rol de un miembro."""
        member = (
            db.query(ChannelMember)
            .filter(
                ChannelMember.channel_id == channel_id,
                ChannelMember.user_id == user_id,
                ChannelMember.is_active,
            )
            .first()
        )
        if not member:
            raise AppError(404, "Membresía no encontrada", code="membership_not_found")
        member.role = role
        db.commit()
        db.refresh(member)
        return member
