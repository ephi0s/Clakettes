import asyncio

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from app import security


async def _echo_body(request: Request):
    body = await request.body()
    return JSONResponse({"size": len(body)})


def _client() -> TestClient:
    app = Starlette(routes=[Route("/echo", _echo_body, methods=["POST"])])
    app.add_middleware(security.RequestSizeLimitMiddleware)
    return TestClient(app)


def _chunked(length: int):
    def _gen():
        sent = 0
        while sent < length:
            step = min(1024, length - sent)
            sent += step
            yield b"x" * step

    return _gen()


def test_small_chunked_body_passes(monkeypatch):
    monkeypatch.setattr(security, "MAX_BODY_SIZE", 2048)
    response = _client().post("/echo", content=_chunked(1024))
    assert response.status_code == 200
    assert response.json()["size"] == 1024


def test_oversized_chunked_body_rejected(monkeypatch):
    monkeypatch.setattr(security, "MAX_BODY_SIZE", 2048)
    response = _client().post("/echo", content=_chunked(4096))
    assert response.status_code == 413


def test_declared_content_length_rejected(monkeypatch):
    monkeypatch.setattr(security, "MAX_BODY_SIZE", 16)
    response = _client().post("/echo", content=b"x" * 32)
    assert response.status_code == 413


def test_memory_stays_bounded_for_endless_stream(monkeypatch):
    monkeypatch.setattr(security, "MAX_BODY_SIZE", 1024)

    async def endless():
        while True:
            yield b"x" * 512

    async def _run():
        app = Starlette(routes=[Route("/echo", _echo_body, methods=["POST"])])
        app = security.RequestSizeLimitMiddleware(app)
        sent_messages = []
        received = 0

        async def receive():
            nonlocal received
            received += 512
            return {"type": "http.request", "body": b"x" * 512, "more_body": True}

        async def send(message):
            sent_messages.append(message)

        scope = {
            "type": "http",
            "method": "POST",
            "path": "/echo",
            "headers": [],
            "query_string": b"",
        }
        await app(scope, receive, send)
        return received, sent_messages

    received, sent = asyncio.run(_run())
    assert received <= 1024 + 512
    assert any(m.get("status") == 413 for m in sent)
