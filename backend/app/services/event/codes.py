"""Códigos de entrada imprevisibles para acreditación en puerta."""

import secrets


def issue_ticket_code() -> str:
    """Devuelve un código opaco de 192 bits de entropía (no derivado del id)."""
    return secrets.token_urlsafe(24)
