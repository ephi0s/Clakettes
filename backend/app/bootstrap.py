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
    """Devuelve la revisión de Alembic sellada en la BD, o None si no existe.

    Lee la tabla interna ``alembic_version``. Es best-effort y nunca lanza.
    """
    try:
        from sqlalchemy import text

        with engine.connect() as connection:
            row = connection.execute(text("SELECT version_num FROM alembic_version")).first()
            return row[0] if row else None
    except Exception:
        return None


def _warn_about_dav_transport():
    """Avisa en producción si no se puede verificar que DAV viaja por HTTPS.

    El token DAV es una credencial bearer en la URL: sin TLS se filtra a proxies
    y a la red. La redacción en logs no evita la exposición en el transporte.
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
    """Importa la API de Alembic evitando que la carpeta local ``alembic/`` la tape.

    Al ejecutar desde ``backend/``, ``alembic/`` local colisiona con el paquete
    instalado; se retira temporalmente del ``sys.path`` para importar el real.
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
    """Ejecuta Alembic en subproceso para evitar el sombreado de ``alembic/`` local."""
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
    """Lleva la BD a la última revisión de Alembic en cada arranque.

    Si falla, aborta el arranque para no servir con esquema desfasado.
    ``SKIP_AUTO_MIGRATE=1`` omite la migración; en tests (``TESTING``) la suite
    gestiona el esquema con ``create_all``.
    """
    if is_testing():
        return
    if os.getenv("SKIP_AUTO_MIGRATE", "").strip().lower() in ("1", "true", "yes", "on"):
        logger.info("SKIP_AUTO_MIGRATE set — skipping automatic Alembic upgrade")
        return
    _run_alembic(["upgrade", "head"])
    logger.info("Database migrated to latest Alembic revision")


def _ensure_version_stamp() -> None:
    """Sella con la revisión actual una BD sin versión de Alembic.

    Las BD creadas con ``create_all`` (dev/test) no tienen fila en
    ``alembic_version``; un ``upgrade head`` posterior reejecutaría migraciones
    ya reflejadas en el esquema. Sellar registra qué versión de código creó la
    BD. Solo fuera de producción: en prod una versión desconocida requiere
    revisión manual.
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
    """Crea el usuario admin por defecto en el primer arranque (solo desarrollo).

    Crea `admin` con contraseña `setup` si no existe; debe cambiarse en el
    primer inicio de sesión. No se ejecuta en producción.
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
    """Elimina sesiones de login revocadas o caducadas (RGPD art. 5, limitación del plazo)."""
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
    """Marca como expirados en el arranque los roles temporales vencidos."""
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
