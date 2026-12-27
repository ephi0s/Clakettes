"""Fachada del servicio de inscripciones.

La implementación vive en ``app.services.registration`` dividida por agregado;
este módulo mantiene funcionando la ruta de importación histórica.
"""

from app.services.registration import (
    FestivalRegistrationService,
    RegistrationFormLinkService,
    RegistrationFormSectionService,
    RegistrationFormService,
)

__all__ = [
    "FestivalRegistrationService",
    "RegistrationFormLinkService",
    "RegistrationFormSectionService",
    "RegistrationFormService",
]
