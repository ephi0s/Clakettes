"""Modelo Event/Gala — eventos de festival con entradas, asientos e invitados."""

from sqlalchemy import Column, Integer, String, Text, Boolean, Float, ForeignKey, DateTime, Table, UniqueConstraint
from sqlalchemy.orm import relationship
from app.models.base import Base, BaseModel
from app.enums import EventType, SeatStatus, AttendeeStatus, EventVisibilityScope

event_visibility_roles = Table(
    "event_visibility_roles",
    Base.metadata,
    Column("event_id", Integer, ForeignKey("events.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", Integer, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)


class Room(BaseModel):
    """Sala reutilizable (plantilla de sala) desacoplada de los eventos.

    ``festival_id`` nulo indica una sala global reutilizable por cualquier festival;
    en caso contrario pertenece a un festival concreto.
    """

    __tablename__ = "rooms"

    festival_id = Column(Integer, ForeignKey("festivals.id", ondelete="CASCADE"), nullable=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    venue = Column(String(300), nullable=True)
    capacity = Column(Integer, nullable=True)
    layout = Column(Text, nullable=True)  # JSON con secciones/filas/plano
    accessibility = Column(Text, nullable=True)
    is_template = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    metadata_json = Column(Text, nullable=True)

    events = relationship("Event", back_populates="room")


class Event(BaseModel):
    """Evento o gala organizado dentro de un festival.

    Soporta control de aforo, mapa de asientos, tipos de entrada y gestión de
    invitados/VIP. El alcance acordado es ticketing propio integrado (reserva,
    pago y acreditación por código único), pendiente de implementación.

    ``visibility_scope`` controla quién ve el evento en la agenda compartida.
    Cuando es ``EventVisibilityScope.ROLES``, los roles permitidos se listan en
    la tabla ``event_visibility_roles`` (ver ``visibility_roles``).
    """

    __tablename__ = "events"

    festival_id = Column(Integer, ForeignKey("festivals.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    short_description = Column(String(500), nullable=True)
    event_type = Column(String(50), nullable=False, default=EventType.OTHER.value)

    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=True)
    location = Column(String(300), nullable=True)
    venue = Column(String(300), nullable=True)
    room_id = Column(Integer, ForeignKey("rooms.id", ondelete="SET NULL"), nullable=True, index=True)
    venue_latitude = Column(Float, nullable=True)
    venue_longitude = Column(Float, nullable=True)

    has_external_page = Column(Boolean, default=False)
    external_url = Column(String(500), nullable=True)
    internal_page_enabled = Column(Boolean, default=True)

    capacity = Column(Integer, nullable=True)
    show_seat_map = Column(Boolean, default=False)
    is_public = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)
    visibility_scope = Column(String(30), nullable=False, default=EventVisibilityScope.PUBLIC.value, index=True)
    image_url = Column(String(500), nullable=True)
    color = Column(String(7), nullable=True)  # Color hex para calendario/gantt

    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    sort_order = Column(Integer, default=0)

    festival = relationship("Festival", back_populates="events")
    room = relationship("Room", back_populates="events")
    ticket_types = relationship("EventTicketType", back_populates="event", cascade="all, delete-orphan")
    seats = relationship("EventSeat", back_populates="event", cascade="all, delete-orphan")
    reservations = relationship("EventReservation", back_populates="event", cascade="all, delete-orphan")
    attendees = relationship("EventAttendee", back_populates="event", cascade="all, delete-orphan")
    creator = relationship("User", foreign_keys=[created_by])
    awards = relationship("Award", back_populates="event")
    rulebooks = relationship("FestivalRulebook", back_populates="event")
    screenings = relationship(
        "EventScreening", back_populates="event", cascade="all, delete-orphan", order_by="EventScreening.sort_order"
    )
    visibility_roles = relationship("Role", secondary=event_visibility_roles, lazy="selectin")

    @property
    def screening_shortfilm_ids(self) -> list[int]:
        items = sorted(self.screenings or [], key=lambda s: s.sort_order or 0)
        return [s.shortfilm_id for s in items]

    @property
    def visible_role_ids(self) -> list[int]:
        """IDs de los roles que pueden ver este evento (vacío salvo que el ámbito sea ROLES)."""
        return [role.id for role in self.visibility_roles]

    def is_visible_to(self, user) -> bool:
        """Devuelve True cuando *user* (puede ser None) puede ver este evento.

        Refleja el SQL usado por ``CalendarService`` para que ambas rutas coincidan.
        """
        scope = self.visibility_scope or EventVisibilityScope.PUBLIC.value
        if scope == EventVisibilityScope.PUBLIC.value:
            return True
        if user is None:
            return False
        if scope == EventVisibilityScope.ATTENDEES_ONLY.value:
            return any(a.user_id == user.id and not a.is_hidden for a in self.attendees)
        if scope == EventVisibilityScope.FESTIVAL_MEMBERS.value:
            return any(f.id == self.festival_id for f in user.festivals)
        role_ids = {r.id for r in self.visibility_roles}
        if not role_ids:
            return False
        return any(
            ur.role_id in role_ids and (ur.festival_id == self.festival_id or ur.festival_id is None)
            for ur in user.user_roles
        )

    def __repr__(self):
        return f"<Event(id={self.id}, title='{self.title}', type='{self.event_type}')>"


class EventTicketType(BaseModel):
    """Tipo de entrada de un evento: define precio, aforo y disponibilidad."""

    __tablename__ = "event_ticket_types"

    event_id = Column(Integer, ForeignKey("events.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    price = Column(Float, default=0.0)
    currency = Column(String(3), default="EUR")
    capacity = Column(Integer, nullable=True)
    sold_count = Column(Integer, default=0)
    reserved_count = Column(Integer, default=0)
    assigned_count = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    is_hidden = Column(Boolean, default=False)
    sort_order = Column(Integer, default=0)
    color = Column(String(7), nullable=True)  # Color para el mapa de asientos

    event = relationship("Event", back_populates="ticket_types")
    attendees = relationship("EventAttendee", back_populates="ticket_type")
    seats = relationship("EventSeat", back_populates="ticket_type")

    @property
    def available_count(self) -> int:
        if self.capacity is None:
            return None
        return self.capacity - self.sold_count - self.reserved_count - self.assigned_count

    def __repr__(self):
        return f"<EventTicketType(name='{self.name}', price={self.price})>"


class EventSeat(BaseModel):
    """Asiento individual dentro del recinto de un evento (para selección/asignación)."""

    __tablename__ = "event_seats"
    __table_args__ = (UniqueConstraint("event_id", "section", "row_label", "number", name="uq_event_seat_location"),)

    event_id = Column(Integer, ForeignKey("events.id"), nullable=False, index=True)
    ticket_type_id = Column(Integer, ForeignKey("event_ticket_types.id"), nullable=True)
    section = Column(String(100), nullable=True)  # p. ej. "Patio", "Balcón", "VIP"
    row_label = Column(String(10), nullable=False)
    number = Column(Integer, nullable=False)
    label = Column(String(20), nullable=True)  # Etiqueta personalizada
    status = Column(String(20), nullable=False, default=SeatStatus.AVAILABLE.value)
    x_position = Column(Float, nullable=True)  # Para el mapa visual de asientos
    y_position = Column(Float, nullable=True)  # Para el mapa visual de asientos
    is_accessible = Column(Boolean, default=False)  # Accesible en silla de ruedas
    notes = Column(Text, nullable=True)

    event = relationship("Event", back_populates="seats")
    ticket_type = relationship("EventTicketType", back_populates="seats")
    attendee = relationship("EventAttendee", back_populates="seat", uselist=False)

    def __repr__(self):
        return f"<EventSeat(event_id={self.event_id}, {self.row_label}{self.number})>"


class EventReservation(BaseModel):
    """Reserva de un evento: agrupa uno o más asistentes bajo una misma reserva."""

    __tablename__ = "event_reservations"

    event_id = Column(Integer, ForeignKey("events.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Quién hizo la reserva
    status = Column(String(20), nullable=False, default="pending")
    total_quantity = Column(Integer, default=1)
    notes = Column(Text, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    is_hidden = Column(Boolean, default=False)
    confirmed_at = Column(DateTime, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)

    event = relationship("Event", back_populates="reservations")
    user = relationship("User", foreign_keys=[user_id])
    creator = relationship("User", foreign_keys=[created_by])
    attendees = relationship("EventAttendee", back_populates="reservation", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<EventReservation(id={self.id}, status='{self.status}')>"


class EventAttendee(BaseModel):
    """Asistente individual a un evento; puede tener un asiento reservado/asignado."""

    __tablename__ = "event_attendees"
    __table_args__ = (UniqueConstraint("seat_id", name="uq_event_attendee_seat"),)

    event_id = Column(Integer, ForeignKey("events.id"), nullable=False, index=True)
    reservation_id = Column(Integer, ForeignKey("event_reservations.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Usuario de la plataforma (null para invitados)
    seat_id = Column(Integer, ForeignKey("event_seats.id"), nullable=True)
    ticket_type_id = Column(Integer, ForeignKey("event_ticket_types.id"), nullable=True)

    status = Column(String(20), nullable=False, default=AttendeeStatus.REGISTERED.value)
    invited_by = Column(Integer, ForeignKey("users.id"), nullable=True)  # Quién asignó/invitó
    is_guest = Column(Boolean, default=False)  # Persona no registrada en la plataforma
    is_hidden = Column(Boolean, default=False)  # Oculto en la vista pública
    guest_name = Column(String(200), nullable=True)
    guest_email = Column(String(200), nullable=True)
    guest_phone = Column(String(50), nullable=True)
    checked_in_at = Column(DateTime, nullable=True)
    ticket_code = Column(String(64), nullable=True, unique=True, index=True)
    notes = Column(Text, nullable=True)

    event = relationship("Event", back_populates="attendees")
    reservation = relationship("EventReservation", back_populates="attendees")
    user = relationship("User", foreign_keys=[user_id])
    seat = relationship("EventSeat", back_populates="attendee")
    ticket_type = relationship("EventTicketType", back_populates="attendees")
    inviter = relationship("User", foreign_keys=[invited_by])

    def __repr__(self):
        name = self.guest_name or f"user={self.user_id}"
        return f"<EventAttendee(event_id={self.event_id}, {name})>"
