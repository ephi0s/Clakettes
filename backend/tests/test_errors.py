import asyncio
import json

from app.errors import AppError, from_domain_error
from app.main import app_error_handler


def test_from_domain_error_maps_status_and_code():
    bad = from_domain_error(ValueError("dato inválido"))
    assert bad.status_code == 400
    assert bad.code == "bad_request"
    assert bad.detail == "dato inválido"

    denied = from_domain_error(PermissionError("sin permiso"))
    assert denied.status_code == 403
    assert denied.code == "forbidden"


def test_app_error_handler_serializes_code():
    response = asyncio.run(app_error_handler(None, AppError(409, "conflicto", code="conflict")))
    assert response.status_code == 409
    assert json.loads(response.body) == {"detail": "conflicto", "code": "conflict"}
