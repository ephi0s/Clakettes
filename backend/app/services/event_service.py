"""Fachada del servicio de eventos.

La implementación vive en ``app.services.event`` dividida por agregado; este
módulo mantiene funcionando la ruta de importación histórica.
"""

from app.services.event import (
    EventAttendeeService,
    EventReservationService,
    EventSeatService,
    EventService,
    EventTicketTypeService,
)

__all__ = [
    "EventAttendeeService",
    "EventReservationService",
    "EventSeatService",
    "EventService",
    "EventTicketTypeService",
]
