from fastapi import Request

from app.http_utils import client_ip


def _request(peer: str, forwarded: str | None = None) -> Request:
    headers = [(b"x-forwarded-for", forwarded.encode())] if forwarded else []
    return Request({"type": "http", "client": (peer, 1234), "headers": headers})


def test_forwarded_for_ignored_without_trusted_proxy(monkeypatch):
    monkeypatch.delenv("FORWARDED_ALLOW_IPS", raising=False)
    assert client_ip(_request("1.2.3.4", "9.9.9.9")) == "1.2.3.4"


def test_forwarded_for_honoured_from_trusted_proxy(monkeypatch):
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "10.0.0.0/8, 1.2.3.4")
    assert client_ip(_request("10.1.2.3", "9.9.9.9, 10.1.2.3")) == "9.9.9.9"
    assert client_ip(_request("1.2.3.4", "8.8.8.8")) == "8.8.8.8"
