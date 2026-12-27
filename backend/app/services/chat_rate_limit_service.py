"""Limitación de tasa de chat por ventana deslizante, acotada a nodo y usuario.

Usa el limitador SQLite compartido como respaldo.
"""

import json
import math
import time
from urllib.parse import urlparse

from fastapi import Depends, Request

from app.auth import get_current_user
from app.errors import AppError
from app.config import settings
from app.rate_limiter import RateLimiter

_KEY_PREFIX = "chat:"


class ChatRateLimitService:
    def __init__(self, max_messages: int = 10, window_seconds: int = 60, ttl_seconds: int = 300):
        self.max_messages = max_messages
        self.window_seconds = window_seconds
        self.ttl_seconds = ttl_seconds
        self._limiter = RateLimiter()

    @staticmethod
    def _key(node_domain: str, user_id: int | str) -> str:
        return _KEY_PREFIX + json.dumps([str(node_domain or "local"), str(user_id)], separators=(",", ":"))

    def _retry_after(self, key: str, window: int, now: float) -> int:
        row = self._limiter._conn.execute(
            "SELECT MIN(timestamp) FROM rate_limits WHERE key = ? AND timestamp >= ?",
            (key, now - window),
        ).fetchone()
        oldest = row[0] if row else None
        if oldest is None:
            return 1
        return max(1, math.ceil(oldest + window - now))

    def check(
        self,
        node_domain: str,
        user_id: int | str,
        max_messages: int | None = None,
        window_seconds: int | None = None,
    ) -> tuple[bool, int]:
        limit = self.max_messages if max_messages is None else max_messages
        window = self.window_seconds if window_seconds is None else window_seconds
        key = self._key(node_domain, user_id)
        now = time.time()
        if self._limiter.check(key, limit, window):
            return True, 0
        return False, self._retry_after(key, window, now)

    def reset(self, node_domain: str | None = None, user_id: int | str | None = None) -> None:
        conn = self._limiter._conn
        if node_domain is None and user_id is None:
            conn.execute("DELETE FROM rate_limits WHERE key LIKE ?", (_KEY_PREFIX + "%",))
            conn.commit()
            return
        rows = conn.execute("SELECT DISTINCT key FROM rate_limits WHERE key LIKE ?", (_KEY_PREFIX + "%",)).fetchall()
        for (key,) in rows:
            try:
                key_node, key_user = json.loads(key[len(_KEY_PREFIX) :])
            except (ValueError, TypeError):
                continue
            if key_node != str(node_domain or "local"):
                continue
            if user_id is not None and key_user != str(user_id):
                continue
            conn.execute("DELETE FROM rate_limits WHERE key = ?", (key,))
        conn.commit()

    def snapshot(self) -> list[dict]:
        now = time.time()
        conn = self._limiter._conn
        rows = conn.execute(
            "SELECT key, COUNT(*) FROM rate_limits WHERE key LIKE ? AND timestamp >= ? GROUP BY key ORDER BY key",
            (_KEY_PREFIX + "%", now - self.window_seconds),
        ).fetchall()
        result = []
        for key, count in rows:
            try:
                node_domain, user_id = json.loads(key[len(_KEY_PREFIX) :])
            except (ValueError, TypeError):
                continue
            try:
                parsed_user_id: int | str = int(user_id)
            except ValueError:
                parsed_user_id = user_id
            result.append({"node_domain": node_domain, "user_id": parsed_user_id, "count": count})
        return result


chat_rate_limit = ChatRateLimitService()


def resolve_node_domain(request: Request) -> str:
    peer_domain = getattr(request.state, "peer_domain", None)
    if peer_domain:
        return str(peer_domain)
    configured = getattr(settings, "PUBLIC_BASE_URL", None) or "local"
    configured = str(configured)
    if "://" not in configured:
        configured = f"//{configured}"
    parsed = urlparse(configured)
    return parsed.netloc or parsed.path or "local"


async def enforce_chat_rate_limit(request: Request, current_user=Depends(get_current_user)):
    allowed, retry_after = chat_rate_limit.check(resolve_node_domain(request), current_user.id)
    if not allowed:
        raise AppError(
            429,
            "Se ha superado el límite de mensajes del chat",
            code="rate_limited",
            headers={"Retry-After": str(retry_after)},
        )
    return current_user
