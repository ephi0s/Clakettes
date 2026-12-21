"""Small HTTP helpers shared by routers and middleware."""

import ipaddress
import os

from fastapi import Request


def _trusted_networks() -> list[ipaddress._BaseNetwork]:
    raw = os.environ.get("FORWARDED_ALLOW_IPS", "")
    networks = []
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        try:
            networks.append(ipaddress.ip_network(item, strict=False))
        except ValueError:
            continue
    return networks


def client_ip(request: Request) -> str:
    """Return the real client address.

    ``X-Forwarded-For`` is only honoured when the immediate peer is a configured
    trusted proxy, so clients cannot spoof their IP by sending the header
    directly.
    """
    peer = request.client.host if request.client else ""
    forwarded = request.headers.get("x-forwarded-for", "")
    if peer and forwarded:
        try:
            peer_address = ipaddress.ip_address(peer)
        except ValueError:
            peer_address = None
        if peer_address is not None and any(peer_address in net for net in _trusted_networks()):
            candidate = forwarded.split(",", 1)[0].strip()
            try:
                return str(ipaddress.ip_address(candidate))
            except ValueError:
                pass
    return peer or "unknown"
