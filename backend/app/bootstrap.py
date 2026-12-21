"""Arranque del backend: migraciones, sellado de versión y mantenimiento inicial."""

import logging
import os
import subprocess
import sys
from pathlib import Path

from app.config import is_testing, settings
from app.database import SessionLocal, engine
from app.models.user import User
from app.services.user_service import hash_password

logger = logging.getLogger(__name__)


def get_db_revision() -> str | None:
    """Return the Alembic revision stamped in the database, if any.

    This is the internal marker the backend uses to know whether the schema
    is up to date: the ``alembic_version`` table holds a single
    ``version_num`` row. ``None`` means the database has never been migrated.
    Best-effort — never raises.
    """
    try:
        from sqlalchemy import text

        with engine.connect() as connection:
            row = connection.execute(text("SELECT version_num FROM alembic_version")).first()
            return row[0] if row else None
    except Exception:
        return None


def _warn_about_dav_transport():
    """Warn when a production deployment may expose DAV tokens over plain HTTP.

    The DAV token is a long-lived bearer credential that clients are expected to
    put in the URL. Over HTTP it leaks to proxies and to anyone reading the
    network, so a production run without a trusted proxy in front cannot be
    verified as TLS-terminated.
    """
    if not settings.is_production:
        return
    logger.warning(
        "CalDAV tokens are bearer credentials sent in the URL. "
        "Terminate TLS in front of this service; the token is redacted from "
        "access logs but never from the wire."
    )
    if not os.environ.get("FORWARDED_ALLOW_IPS"):
        logger.warning(
            "FORWARDED_ALLOW_IPS is not set, so this process cannot verify that "
            "requests arrived over HTTPS. Set it to the address of your reverse "
            "proxy and run uvicorn with --proxy-headers."
        )


def _alembic_api():
    """Import alembic's command/Config bypassing local shadowing.

    Running from ``backend/`` puts that directory first on ``sys.path``, so
    plain ``from alembic import ...`` resolves to our local ``alembic/``
    migrations folder instead of the installed package. Temporarily drop the
    entries that cause the collision.
    """
    backend_dir = Path(__file__).resolve().parent.parent
    saved = list(sys.path)

    def _collides(entry: str) -> bool:
        if entry in ("", os.getcwd()):
            return True
        try:
            return Path(entry).resolve() == backend_dir
        except Exception:
            return False

    sys.path = [p for p in saved if not _collides(p)]
    try:
        from alembic import command
        from alembic.config import Config

        return command, Config
    finally:
        sys.path = saved


def _run_alembic(args: list[str]) -> None:
    """Run an Alembic command via subprocess to avoid local ``alembic/`` shadowing."""
    backend_dir = Path(__file__).resolve().parent.parent
    exe = "alembic.exe" if os.name == "nt" else "alembic"
    candidate = Path(sys.executable).parent / exe
    alembic_cmd = str(candidate) if candidate.exists() else exe
    result = subprocess.run(
        [alembic_cmd, "-c", str(backend_dir / "alembic.ini"), *args],
        cwd=str(backend_dir),
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        logger.error("Alembic %s failed:\n%s", " ".join(args), result.stderr)
        raise RuntimeError(result.stderr)


def _run_migrations() -> None:
    """Bring the database to the latest Alembic revision on every boot.

    Hot-update safe: pulling code with new models never requires a manual
    database reconfiguration — the app converges the schema itself before
    serving. A failed upgrade aborts startup instead of serving a stale schema.
    Set ``SKIP_AUTO_MIGRATE=1`` to opt out (e.g. externally managed
    production databases). Always skipped under ``TESTING=true``, where the
    suite owns the schema via ``create_all``.
    """
    if is_testing():
        return
    if os.getenv("SKIP_AUTO_MIGRATE", "").strip().lower() in ("1", "true", "yes", "on"):
        logger.info("SKIP_AUTO_MIGRATE set — skipping automatic Alembic upgrade")
        return
    _run_alembic(["upgrade", "head"])
    logger.info("Database migrated to latest Alembic revision")


def _ensure_version_stamp() -> None:
    """Stamp a version-less database with the current Alembic head.

    Databases born from ``create_all`` (dev/test) have no ``alembic_version``
    row, so a later ``upgrade head`` would replay every migration from the
    base and collide with existing tables. Stamping them at creation records
    which code version produced the schema, keeping future upgrades
    incremental. Only runs outside production: in prod an unknown version
    means something actually failed and must be investigated, not masked.
    """
    if settings.is_production:
        if get_db_revision() is None:
            logger.warning("Database has no alembic version — run `alembic upgrade head` manually")
        return
    if get_db_revision() is not None:
        return
    try:
        _run_alembic(["stamp", "head"])
        logger.info("Stamped version-less database with current Alembic head")
    except Exception:
        logger.exception("Could not stamp Alembic version")


def _init_admin_user():
    """Create the default admin user on first startup (development only).

    Only runs in non-production environments. Creates user 'admin' with
    password 'setup' — MUST be changed on first login.
    Skipped if admin user already exists.
    """
    if settings.is_production:
        return
    db = SessionLocal()
    try:
        if db.query(User).filter(User.username == "admin").first():
            return
        admin = User(
            username="admin",
            email="admin@clakettes.com",
            password_hash=hash_password("setup"),
            full_name="Administrator",
            role="admin",
            bio="Platform administrator for Clakettes",
            is_active=True,
            is_public=True,
        )
        db.add(admin)
        db.commit()
        logger.info("Default admin user created (username=admin, password=setup)")
    finally:
        db.close()


def _purge_expired_sessions() -> None:
    """Delete revoked/expired login sessions (RGPD art. 5 — limitación del plazo)."""
    try:
        from app.services.auth_session_service import AuthSessionService

        db = SessionLocal()
        try:
            removed = AuthSessionService().purge_expired(db)
        finally:
            db.close()
        if removed:
            logger.info("Purged %d expired login sessions", removed)
    except Exception:
        logger.exception("Session purge failed")


def _expire_roles() -> None:
    """Mark time-limited roles whose deadline has passed as expired on boot."""
    try:
        from app.services.role_service import RoleService

        db = SessionLocal()
        try:
            expired = RoleService().expire_time_limited_roles(db)
        finally:
            db.close()
        if expired:
            logger.info("Expired %d time-limited role assignments", expired)
    except Exception:
        logger.exception("Role expiry pass failed")
