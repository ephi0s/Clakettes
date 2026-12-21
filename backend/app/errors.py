"""Errores de negocio con código estable para i18n en el cliente."""

from fastapi import HTTPException


class AppError(HTTPException):
    """HTTPException con un ``code`` estable que el cliente puede traducir."""

    def __init__(self, status_code: int, detail: str, code: str | None = None, headers: dict | None = None):
        super().__init__(status_code=status_code, detail=detail, headers=headers)
        self.code = code


def from_domain_error(exc: Exception) -> AppError:
    """Mapea errores de dominio de los servicios a un AppError."""
    if isinstance(exc, PermissionError):
        return AppError(403, str(exc), code="forbidden")
    return AppError(400, str(exc), code="bad_request")
