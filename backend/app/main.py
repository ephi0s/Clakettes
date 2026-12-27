"""Clakettes API entry point.

Architecture: FastAPI app with layered structure (Routers → Services → Models).
Initializes database, middleware, routers, and WebSocket chat backend.
"""

import logging
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.gzip import GZipMiddleware
from app.security import (  # noqa: F401  (re-exportados para tests existentes)
    DAV_PREFIX,
    INSECURE_SECRET_KEYS,
    MAX_BODY_SIZE,
    RateLimitMiddleware,
    RedactDavTokenMiddleware,
    RequestIDMiddleware,
    RequestSizeLimitMiddleware,
    SecurityHeadersMiddleware,
    configure_cors,
    configure_trusted_hosts,
    validate_secret_key,
)
from app.routers import (
    federation,
    federation_chat_bridge,
    federation_events,
    federation_portability,
    federation_resilience,
    festival_rulebooks,
    festivals,
    users,
    shortfilms,
    chat,
    chat_moderation,
    auth,
    auth_sessions,
    user_festival,
    uploads,
    search,
    admin,
    notifications,
    roles,
    events,
    event_attendance,
    event_public,
    event_venue,
    channels,
    keys,
    participant_tags,
    user_roles,
    user_aliases,
    user_blocks,
    user_follows,
    validation_rules,
    registration_forms,
    registrations,
    role_groups,
    committees,
    delegations,
    locations,
    location_tags,
    location_images,
    location_relations,
    shortfilm_locations,
    form_definitions,
    calendar,
    dav,
    payments,
    posts,
    badges,
    jury_votes,
)
from app.errors import AppError
from app.bootstrap import (  # noqa: F401  (re-exportados para tests existentes)
    _ensure_version_stamp,
    _expire_roles,
    _init_admin_user,
    _purge_expired_sessions,
    _run_alembic,
    _run_migrations,
    _warn_about_dav_transport,
    get_db_revision,
)
from app.chat_backend import WebSocketChatBackend, chat_backend_registry
from app.chat_backend.durable_queue_backend import DurableQueueBackend
from app.services.message_queue_service import ChatBackendTransport, MessageQueueService
from sqlalchemy import text

from app.database import engine
from app.models.base import Base
from app.config import settings
from app.mtls import MTLSPeerVerificationMiddleware

APP_VERSION = "0.3.0"

logger = logging.getLogger(__name__)

validate_secret_key()


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Application lifespan manager.

    Startup:
    1. Migrate database to latest Alembic revision (all envs; skippable)
    2. Create database tables (dev only safety net; prod uses Alembic)
    3. Create default admin user (dev only)
    4. Purge revoked/expired login sessions (RGPD art. 5)
    5. Initialize WebSocket chat backend

    Shutdown:
    - Stop chat backend gracefully
    """
    _run_migrations()

    from app.config import is_testing

    if not settings.is_production and not is_testing():
        Base.metadata.create_all(bind=engine)
        _ensure_version_stamp()

    _warn_about_dav_transport()

    if not is_testing():
        _init_admin_user()
        _expire_roles()
        _purge_expired_sessions()

    ws_backend = WebSocketChatBackend()
    message_queue = MessageQueueService(transport=ChatBackendTransport(ws_backend))
    chat_backend = DurableQueueBackend(queue=message_queue, delegate=ws_backend)
    chat_backend_registry.register(chat_backend)
    await chat_backend.start()

    yield

    await chat_backend.stop()


app = FastAPI(
    title="Clakettes API",
    description="Backend API for Clakettes film festival management platform",
    version=APP_VERSION,
    lifespan=lifespan,
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
    openapi_url=None if settings.is_production else "/openapi.json",
)

# --- Exception handlers ---


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    """Serializa un AppError con su código estable para que el cliente lo traduzca."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "code": exc.code},
        headers=exc.headers,
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler — catches unhandled exceptions and returns 500.

    Logs full traceback for debugging. Returns generic error message to client
    to avoid leaking internal details.
    """
    request_id = getattr(request.state, "request_id", "-")
    logger.exception("Unhandled exception [request_id=%s]: %s", request_id, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "code": "internal_error", "request_id": request_id},
    )


# --- Middleware (order matters: last added = first executed) ---
# Execution order (outermost to innermost):
# 1. GZipMiddleware - compress responses > 1KB
# 2. SecurityHeadersMiddleware - add security headers
# 3. RequestSizeLimitMiddleware - reject oversized payloads
# 4. RateLimitMiddleware - limit requests per IP (100/60s, /dav gets 600/60s)
# 5. TrustedHostMiddleware - validate Host header (if explicit CORS origins)
# 6. CORSMiddleware - handle CORS preflight and headers
# Las defensas transversales viven en app/security.py; aquí solo se registran.
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestSizeLimitMiddleware)
app.add_middleware(
    RateLimitMiddleware, max_requests=100, window_seconds=60, dav_max_requests=600, dav_window_seconds=60
)

uploads_dir = Path("uploads")
uploads_dir.mkdir(exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")

configure_trusted_hosts(app)
app.add_middleware(MTLSPeerVerificationMiddleware, require_mtls=settings.MTLS_REQUIRED)
configure_cors(app)

app.add_middleware(RequestIDMiddleware)
# Outermost on purpose: it rewrites the ASGI scope after every inner layer has
# answered, so uvicorn logs a redacted path while routing and auth stay intact.
app.add_middleware(RedactDavTokenMiddleware)

# --- Routers ---
# Organized by domain. Prefix determines URL path.
# Tags used for OpenAPI/Swagger grouping.
app.include_router(festivals.router, prefix="/api/festivals", tags=["festivals"])
app.include_router(
    festival_rulebooks.router,
    prefix="/api/festivals/{festival_id}/rulebooks",
    tags=["festival-rulebooks"],
)
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(shortfilms.router, prefix="/api/shortfilms", tags=["shortfilms"])
app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
app.include_router(chat_moderation.router, tags=["chat-moderation"])
app.include_router(auth.router, prefix="/api/users", tags=["auth"])
app.include_router(auth_sessions.router, prefix="/api/auth", tags=["auth"])
app.include_router(user_festival.router, prefix="/api/festivals", tags=["user-festival"])
app.include_router(uploads.router, prefix="/api/uploads", tags=["uploads"])
app.include_router(search.router, prefix="/api/search", tags=["search"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])
app.include_router(notifications.router, prefix="/api/notifications", tags=["notifications"])
app.include_router(roles.router, prefix="/api", tags=["roles"])
app.include_router(participant_tags.router, prefix="/api", tags=["participant-tags"])
app.include_router(user_roles.router, prefix="/api", tags=["user-roles"])
app.include_router(user_aliases.router, prefix="/api", tags=["user-aliases"])
app.include_router(user_blocks.router, prefix="/api", tags=["user-blocks"])
app.include_router(user_follows.router, prefix="/api", tags=["user-follows"])
app.include_router(federation.router, prefix="/api", tags=["federation"])
app.include_router(federation_chat_bridge.router, prefix="/api", tags=["federation-chat-bridge"])
app.include_router(federation_events.router, tags=["federation-events"])
app.include_router(federation_portability.router, tags=["federation-portability"])
app.include_router(federation_resilience.router, tags=["federation-resilience"])
app.include_router(validation_rules.router, prefix="/api", tags=["validation-rules"])
app.include_router(registration_forms.router, prefix="/api", tags=["registration-forms"])
app.include_router(registrations.router, prefix="/api", tags=["registrations"])
app.include_router(role_groups.router, prefix="/api", tags=["role-groups"])
app.include_router(committees.router, prefix="/api", tags=["committees"])
app.include_router(delegations.router, prefix="/api", tags=["delegations"])
app.include_router(events.router, prefix="/api", tags=["events"])
app.include_router(event_venue.router, prefix="/api", tags=["events"])
app.include_router(event_attendance.router, prefix="/api", tags=["events"])
app.include_router(event_public.router, prefix="/api", tags=["events"])
app.include_router(channels.router, prefix="/api/channels", tags=["channels"])
app.include_router(keys.router, prefix="/api/users", tags=["e2ee"])
app.include_router(locations.router, prefix="/api/locations", tags=["locations"])
app.include_router(location_tags.router, prefix="/api/locations/{location_id}/tags", tags=["location-tags"])
app.include_router(
    location_images.router,
    prefix="/api/locations/{location_id}/images",
    tags=["location-images"],
)
app.include_router(
    location_relations.router,
    prefix="/api/locations/{location_id}/relations",
    tags=["location-relations"],
)
app.include_router(
    shortfilm_locations.router,
    prefix="/api/shortfilms/{shortfilm_id}/locations",
    tags=["shortfilm-locations"],
)
app.include_router(form_definitions.router, prefix="/api", tags=["forms"])
app.include_router(calendar.router, prefix="/api/calendar", tags=["calendar"])
app.include_router(payments.router, prefix="/api", tags=["payments"])
app.include_router(dav.router, prefix="/dav", tags=["dav"])
app.include_router(posts.router, prefix="/api", tags=["posts"])
app.include_router(badges.router, prefix="/api", tags=["badges"])
app.include_router(jury_votes.router, prefix="/api", tags=["jury-votes"])


@app.get("/")
async def root():
    return {"message": "Clakettes API is running", "version": APP_VERSION}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "db_revision": get_db_revision()}


@app.get("/health/ready")
async def readiness_check():
    db_ok = True
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Readiness check database probe failed")
        db_ok = False

    payload = {
        "status": "ready" if db_ok else "degraded",
        "db_ok": db_ok,
        "db_revision": get_db_revision(),
    }
    status_code = 200 if db_ok else 503
    return JSONResponse(status_code=status_code, content=payload)
