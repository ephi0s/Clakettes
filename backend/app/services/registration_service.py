"""Registration service facade.

The implementation lives in ``app.services.registration`` split by aggregate;
this module keeps the historical import path working.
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
