"""Motor de base de datos, fábrica de sesiones y registro de modelos.

Soporta SQLite (desarrollo) y MariaDB (producción) con pool según el backend.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool, StaticPool
from app.config import settings

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    engine_args["connect_args"] = connect_args
    if ":memory:" in settings.DATABASE_URL:
        engine_args["poolclass"] = StaticPool
    else:
        engine_args["poolclass"] = NullPool
else:
    # MariaDB/MySQL: pool para peticiones concurrentes.
    engine_args["pool_size"] = 10
    engine_args["max_overflow"] = 20
    engine_args["pool_pre_ping"] = True  # Descarta conexiones caídas antes de usarlas.
    engine_args["pool_recycle"] = 3600  # Recicla conexiones para evitar timeouts del servidor.

engine = create_engine(settings.DATABASE_URL, **engine_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """Dependencia FastAPI que proporciona una sesión de BD por petición.

    Hace rollback si la petición falla y cierra la sesión siempre.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
