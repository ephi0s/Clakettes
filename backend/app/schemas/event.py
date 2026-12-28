from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Literal, Optional
from .common import PageBase
from app.enums import AttendeeStatus, ReservationStatus, ScreeningStatus, ScreeningAnnotation, SeatStatus


class RoomBase(BaseModel):
    name: str
    venue: str | None = None
    capacity: int | None = None
    layout: str | None = None
    accessibility: str | None = None
    is_template: bool = False
    is_active: bool = True
    metadata_json: str | None = None


class RoomCreate(RoomBase):
    festival_id: int | None = None


class RoomUpdate(BaseModel):
    name: str | None = None
    venue: str | None = None
    capacity: int | None = None
    layout: str | None = None
    accessibility: str | None = None
    is_template: bool | None = None
    is_active: bool | None = None
    metadata_json: str | None = None


class RoomResponse(RoomBase):
    id: int
    festival_id: int | None = None

    model_config = ConfigDict(from_attributes=True)


class RoomPage(PageBase):
    items: list[RoomResponse]


SeatStatusValue = Literal[tuple(s.value for s in SeatStatus)]
AttendeeStatusValue = Literal[tuple(s.value for s in AttendeeStatus)]
ReservationStatusValue = Literal[tuple(s.value for s in ReservationStatus)]


class EventBase(BaseModel):
    festival_id: int
    title: str
    description: str | None = None
    short_description: str | None = None
    event_type: str = "other"
    start_date: datetime
    end_date: datetime | None = None
    location: str | None = None
    venue: str | None = None
    room_id: int | None = None
    venue_latitude: float | None = None
    venue_longitude: float | None = None
    has_external_page: bool = False
    external_url: str | None = None
    internal_page_enabled: bool = True
    capacity: int | None = None
    show_seat_map: bool = False
    is_public: bool = True
    is_active: bool = True
    visibility_scope: str = "public"
    image_url: str | None = None
    color: str | None = None
    sort_order: int = 0


class EventCreate(EventBase):
    visible_role_ids: list[int] = []
    screening_shortfilm_ids: list[int] = []


class EventUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    short_description: str | None = None
    event_type: str | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    location: str | None = None
    venue: str | None = None
    room_id: int | None = None
    venue_latitude: float | None = None
    venue_longitude: float | None = None
    has_external_page: bool | None = None
    external_url: str | None = None
    internal_page_enabled: bool | None = None
    capacity: int | None = None
    show_seat_map: bool | None = None
    is_public: bool | None = None
    is_active: bool | None = None
    visibility_scope: str | None = None
    image_url: str | None = None
    color: str | None = None
    sort_order: int | None = None
    visible_role_ids: list[int] | None = None
    screening_shortfilm_ids: list[int] | None = None


class EventResponse(EventBase):
    id: int
    created_by: int | None = None
    created_at: datetime
    updated_at: datetime
    visible_role_ids: list[int] = []
    screening_shortfilm_ids: list[int] = []
    ticket_types: list["EventTicketTypeResponse"] = []
    seat_count: int = 0
    attendee_count: int = 0
    available_capacity: int | None = None

    model_config = ConfigDict(from_attributes=True)


class EventTicketTypeBase(BaseModel):
    event_id: int
    name: str
    description: str | None = None
    price: float = 0.0
    currency: str = "EUR"
    capacity: int | None = None
    is_active: bool = True
    is_hidden: bool = False
    sort_order: int = 0
    color: str | None = None


class EventTicketTypeCreate(EventTicketTypeBase):
    pass


class EventTicketTypeUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    price: float | None = None
    currency: str | None = None
    capacity: int | None = None
    is_active: bool | None = None
    is_hidden: bool | None = None
    sort_order: int | None = None
    color: str | None = None


class EventTicketTypeResponse(EventTicketTypeBase):
    id: int
    sold_count: int
    reserved_count: int
    assigned_count: int
    available_count: int | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EventSeatBase(BaseModel):
    event_id: int
    ticket_type_id: int | None = None
    section: str | None = None
    row_label: str
    number: int
    label: str | None = None
    status: SeatStatusValue = SeatStatus.AVAILABLE.value
    x_position: float | None = None
    y_position: float | None = None
    is_accessible: bool = False
    notes: str | None = None


class EventSeatCreate(BaseModel):
    section: str | None = None
    row_label: str
    number: int
    label: str | None = None
    ticket_type_id: int | None = None
    is_accessible: bool = False
    x_position: float | None = None
    y_position: float | None = None


class EventSeatBulkCreate(BaseModel):
    section: str | None = None
    rows: list[str] = []
    numbers_per_row: int = 10
    start_number: int = 1
    ticket_type_id: int | None = None
    prefix: str | None = None


class EventSeatUpdate(BaseModel):
    ticket_type_id: int | None = None
    section: str | None = None
    row_label: str | None = None
    number: int | None = None
    label: str | None = None
    status: SeatStatusValue | None = None
    x_position: float | None = None
    y_position: float | None = None
    is_accessible: bool | None = None
    notes: str | None = None


class EventSeatResponse(EventSeatBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EventAttendeeBase(BaseModel):
    event_id: int
    reservation_id: int | None = None
    user_id: int | None = None
    seat_id: int | None = None
    ticket_type_id: int | None = None
    status: AttendeeStatusValue = AttendeeStatus.REGISTERED.value
    invited_by: int | None = None
    is_guest: bool = False
    is_hidden: bool = False
    guest_name: str | None = None
    guest_email: str | None = None
    guest_phone: str | None = None
    notes: str | None = None


class EventAttendeeCreate(BaseModel):
    user_id: int | None = None
    seat_id: int | None = None
    ticket_type_id: int | None = None
    is_guest: bool = False
    guest_name: str | None = None
    guest_email: str | None = None
    guest_phone: str | None = None
    is_hidden: bool = False
    notes: str | None = None


class EventAttendeeUpdate(BaseModel):
    status: AttendeeStatusValue | None = None
    seat_id: int | None = None
    ticket_type_id: int | None = None
    is_hidden: bool | None = None
    guest_name: str | None = None
    guest_email: str | None = None
    guest_phone: str | None = None
    notes: str | None = None


class EventAttendeeResponse(EventAttendeeBase):
    id: int
    checked_in_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    user: Optional["UserResponse"] = None
    seat: EventSeatResponse | None = None
    ticket_type: EventTicketTypeResponse | None = None

    model_config = ConfigDict(from_attributes=True)


class EventTicketCodeResponse(BaseModel):
    attendee_id: int
    event_id: int
    code: str
    status: str


class EventCheckInRequest(BaseModel):
    code: str


class EventCheckInResponse(BaseModel):
    attendee_id: int
    event_id: int
    status: str
    checked_in_at: datetime | None = None
    user_id: int | None = None
    guest_name: str | None = None


class EventReservationBase(BaseModel):
    event_id: int
    user_id: int | None = None
    status: ReservationStatusValue = ReservationStatus.PENDING.value
    total_quantity: int = 1
    notes: str | None = None
    is_hidden: bool = False


class EventReservationCreate(BaseModel):
    event_id: int
    notes: str | None = None
    attendees: list[EventAttendeeCreate] = []


class EventReservationUpdate(BaseModel):
    status: ReservationStatusValue | None = None
    total_quantity: int | None = None
    notes: str | None = None
    is_hidden: bool | None = None


class EventReservationResponse(EventReservationBase):
    id: int
    created_by: int | None = None
    created_at: datetime
    updated_at: datetime
    confirmed_at: datetime | None = None
    cancelled_at: datetime | None = None
    attendees: list[EventAttendeeResponse] = []

    model_config = ConfigDict(from_attributes=True)


class EventPage(PageBase):
    items: list[EventResponse]


class EventTicketTypePage(PageBase):
    items: list[EventTicketTypeResponse]


class EventSeatPage(PageBase):
    items: list[EventSeatResponse]


class EventReservationPage(PageBase):
    items: list[EventReservationResponse]


class EventAttendeePage(PageBase):
    items: list[EventAttendeeResponse]


class ScreeningItem(BaseModel):
    shortfilm_id: int
    sort_order: int = 0
    title: str | None = None
    duration: int | None = None
    status: str = ScreeningStatus.PENDING.value
    status_reason: str | None = None
    is_disqualified: bool = False
    jury_notes: str | None = None
    minutes: str | None = None
    annotation: str | None = None
    annotated_by: int | None = None
    annotated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class ScreeningStatusUpdate(BaseModel):
    status: ScreeningStatus
    status_reason: str | None = None


class ScreeningNotesUpdate(BaseModel):
    jury_notes: str | None = None
    minutes: str | None = None
    annotation: ScreeningAnnotation | None = None


class EventScreeningsResponse(BaseModel):
    event_id: int
    shortfilm_ids: list[int] = []
    items: list[ScreeningItem] = []
    total_duration: int = 0
    counts_by_status: dict[str, int] = {}


# Referencias adelantadas
from .user import UserResponse  # noqa: E402

EventResponse.model_rebuild()
EventReservationResponse.model_rebuild()
EventAttendeeResponse.model_rebuild()
