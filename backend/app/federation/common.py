"""Helpers compartidos de federación: identidad de pares, firma y autorización.

``app.routers.federation`` reexporta estos nombres para que las rutas y los
módulos externos sigan importándolos igual; este módulo no importa ningún router.
"""

import base64
import json
import os
from datetime import datetime, timezone

import httpx2 as httpx
import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicNumbers
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from fastapi import HTTPException, Request, status
from sqlalchemy.orm import Session

from app.auth import validate_access_token
from app.config import settings
from app.models.trusted_node import TrustedNode
from app.models.user import User
from app.rate_limiter import RateLimiter
from app.services.federation_token_service import FederationTokenService
from app.services.node_peering_service import NodePeeringService
from app.services.node_policy_service import NodePolicyService

federation_token_service = FederationTokenService()

_federation_limiter = RateLimiter()


def _signing_key():
    key_path = getattr(settings, "MTLS_CLIENT_KEY_PATH", None) or os.environ.get("MTLS_CLIENT_KEY_PATH")
    if key_path and os.path.isfile(key_path):
        with open(key_path, "rb") as fh:
            return serialization.load_pem_private_key(fh.read(), password=None)
    return serialization.load_pem_private_key(federation_token_service.private_pem().encode("ascii"), password=None)


def _manifest_signature_payload(manifest: dict) -> dict:
    return {k: v for k, v in manifest.items() if k not in ("signature", "certificate_chain")}


def _canonical_json(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _utc_naive(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


async def _fetch_peer_jwks(issuer: str) -> dict:
    """Descarga el JWKS de un nodo registrado y de confianza.

    El ``iss`` del token no es de confianza: se valida como nombre DNS y se
    comprueba contra ``trusted_nodes`` antes de abrir cualquier conexión.
    Así un token arbitrario no puede convertir el servidor en un proxy SSRF.
    """
    from app.database import SessionLocal
    from app.security import is_safe_peer_domain

    domain = issuer.strip().lower() if isinstance(issuer, str) else ""
    if not is_safe_peer_domain(domain):
        raise ValueError("emisor de federación no válido")

    db = SessionLocal()
    try:
        node = NodePeeringService().get_by_domain(db, domain)
    finally:
        db.close()
    if node is None or not node.allowed or getattr(node, "revoked_at", None) is not None:
        raise ValueError("el emisor de federación no es un nodo de confianza")

    jwks_url = f"https://{domain}/api/federation/.well-known/jwks.json"
    async with httpx.AsyncClient(follow_redirects=False, trust_env=False) as client:
        response = await client.get(jwks_url, timeout=10)
        response.raise_for_status()
        if len(response.content) > 1024 * 1024:
            raise ValueError("la respuesta JWKS es demasiado grande")
        return response.json()


def _check_federation_rate_limit(request: Request):
    from app.config import is_testing

    if is_testing():
        return
    ip = request.client.host if request.client else "unknown"
    if not _federation_limiter.check(f"federation:{ip}", 60, 60):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demasiadas solicitudes de federación. Inténtalo de nuevo más tarde.",
        )


def _require_peer(request: Request) -> TrustedNode | None:
    """Exige identidad de nodo verificada vía mTLS cuando MTLS_REQUIRED está activo.

    En desarrollo (MTLS_REQUIRED=False) devuelve None sin bloquear, para no romper
    los placeholders de prueba. En producción, rechaza si no hay peer verificado.
    """
    if not settings.MTLS_REQUIRED:
        return None
    peer = getattr(request.state, "peer_node", None)
    if peer is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Se requiere identidad mTLS del par",
        )
    return peer


def _require_admin(current_user: User):
    if current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Solo administradores")


async def get_current_federation_peer(request: Request) -> dict | None:
    """Valida un Bearer token de federación entrante contra la clave pública JWKS del emisor.

    Extrae el ``iss`` del token sin verificar (para saber qué nodo lo firmó) y
    valida la firma contra el JWKS de ese nodo. Retorna el payload o None.
    """
    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer "):
        return None
    token = auth[7:].strip()
    if not token:
        return None
    try:
        unverified = jwt.decode(token, options={"verify_signature": False})
    except jwt.PyJWTError:
        return None
    issuer = unverified.get("iss")
    if not issuer:
        return None
    try:
        jwks = await _fetch_peer_jwks(issuer)
    except Exception:
        return None
    keys = jwks.get("keys", [])
    if not keys:
        return None
    key = keys[0]
    n = int.from_bytes(base64.urlsafe_b64decode(key["n"] + "=="), "big")
    e = int.from_bytes(base64.urlsafe_b64decode(key["e"] + "=="), "big")
    public_numbers = RSAPublicNumbers(e, n)
    public_key = public_numbers.public_key()
    public_pem = public_key.public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo).decode("ascii")
    try:
        payload = jwt.decode(
            token,
            public_pem,
            algorithms=["RS256"],
            audience="clakettes-federation",
            issuer=issuer,
            options={"require": ["exp", "iss", "aud", "sub", "typ"]},
        )
        if payload.get("typ") != "federation":
            return None
        return payload
    except jwt.PyJWTError:
        return None


async def _resolve_peer_node(request: Request, claimed: str | None = None) -> str:
    peer = getattr(request.state, "peer_node", None)
    domain = getattr(peer, "node_domain", None) if peer is not None else None
    if not domain:
        token_peer = await get_current_federation_peer(request)
        if token_peer is not None:
            domain = token_peer.get("issuer_node") or token_peer.get("iss")
        elif settings.is_production:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Se requiere identidad verificada del par",
            )
    claimed = claimed.strip() if isinstance(claimed, str) else ""
    if domain and claimed and domain != claimed:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No puede actuar en nombre de otro nodo")
    node = domain or claimed
    if not node:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Se requiere el nodo")
    return node


def _ref_domain(ref: str) -> str | None:
    if "@" in ref:
        return ref.rsplit("@", 1)[1].strip().lower() or None
    parts = ref.split(":")
    if len(parts) >= 4 and parts[0] == "did" and parts[1] == "clakettes":
        return parts[2].strip().lower() or None
    return None


async def _authorize_user_ref_access(request: Request, db: Session, user: User, user_ref: str, action: str) -> None:
    """Autoriza operaciones sobre un usuario por token local o por nodo federado.

    El usuario solo puede actuar sobre sí mismo; un administrador puede hacerlo
    sobre cualquiera; un nodo par solo sobre usuarios de su propio dominio.
    """
    auth = request.headers.get("authorization", "")
    token = auth[7:].strip() if auth.startswith("Bearer ") else None
    if token:
        result = validate_access_token(db, token)
        if result is not None:
            app_user = db.query(User).filter(User.id == result[0]).first()
            if app_user is not None and (app_user.id == user.id or app_user.role == "admin"):
                return

    peer_domain = None
    peer = getattr(request.state, "peer_node", None)
    if peer is not None:
        peer_domain = getattr(peer, "node_domain", None)
    if not peer_domain:
        token_peer = await get_current_federation_peer(request)
        if token_peer is not None:
            peer_domain = token_peer.get("issuer_node") or token_peer.get("iss")

    ref_domain = _ref_domain(user_ref)
    if (
        isinstance(peer_domain, str)
        and peer_domain.strip()
        and ref_domain is not None
        and peer_domain.strip().lower() == ref_domain
        and NodePolicyService().is_allowed(db, peer_domain)
    ):
        return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="No tienes permiso para realizar esta acción sobre este usuario",
    )
