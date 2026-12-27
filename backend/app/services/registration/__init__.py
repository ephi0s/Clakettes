"""Servicios de inscripciones divididos por agregado; reexportados desde app.services.registration_service."""

from app.services.registration.form import RegistrationFormService
from app.services.registration.link import RegistrationFormLinkService
from app.services.registration.registration import FestivalRegistrationService
from app.services.registration.section import RegistrationFormSectionService

__all__ = [
    "FestivalRegistrationService",
    "RegistrationFormLinkService",
    "RegistrationFormSectionService",
    "RegistrationFormService",
]
