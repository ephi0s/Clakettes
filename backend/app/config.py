"""Configuración de la aplicación vía variables de entorno.

Carga valores desde ``.env`` con pydantic-settings; las variables de entorno
tienen prioridad. En producción deben definirse SECRET_KEY, DATABASE_URL
(MariaDB), CORS_ORIGINS explícito y APP_ENV=production.
"""

import os

from pydantic_settings import BaseSettings, SettingsConfigDict


def is_testing() -> bool:
    """Indica si el proceso se ejecuta en modo pruebas."""
    return os.environ.get("TESTING", "").strip().lower() in ("1", "true", "yes", "on")


class Settings(BaseSettings):
    """Configuración central del backend de Clakettes."""

    # Entorno: "development", "production", "testing".
    APP_ENV: str = "development"

    # Base de datos: SQLite en desarrollo, MariaDB en producción.
    # Ejemplos: sqlite:///./clakettes.db
    #           mariadb+pymysql://user:pass@host:3306/dbname
    DATABASE_URL: str = "sqlite:///./clakettes.db"

    # Clave JWT obligatoria (sin valor por defecto para fallar pronto).
    # Generar con: python -c "import secrets; print(secrets.token_urlsafe(64))"
    SECRET_KEY: str

    # Claims issuer/audience validados al decodificar el JWT.
    JWT_ISSUER: str = "clakettes"
    JWT_AUDIENCE: str = "clakettes-api"

    # Vida del access token en minutos.
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Orígenes CORS permitidos (separados por coma). Vacío/"*" permite todos.
    # En producción debe ser una lista explícita.
    CORS_ORIGINS: str | None = None

    # Origen público del despliegue, sin barra final (ej. "https://clakettes.com").
    # Se usa para emitir URLs absolutas en ICS; si no se define, se omite la
    # propiedad URL para no generar una referencia relativa inválida (RFC 5545).
    PUBLIC_BASE_URL: str | None = None

    # mTLS entre nodos federados (Fase 2): exige certificado de cliente válido
    # y registrado en trusted_nodes para los endpoints /api/federation.
    MTLS_REQUIRED: bool = False
    MTLS_CA_BUNDLE_PATH: str | None = None
    MTLS_CLIENT_CERT_PATH: str | None = None
    MTLS_CLIENT_KEY_PATH: str | None = None

    # Pagos online: "mock" por defecto hasta configurar una pasarela real.
    PAYMENTS_PROVIDER: str = "mock"
    MOCK_PAYMENTS_FORCE_FAIL: bool = False
    MOCK_WEBHOOK_SECRET: str = ""
    # Stripe (requiere `pip install stripe` y claves del panel de Stripe).
    STRIPE_SECRET_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""
    # Redsys (firma HMAC_SHA256_V1 sin SDK; sandbox apunta a sis-t.redsys.es).
    REDSYS_MERCHANT_CODE: str = ""
    REDSYS_TERMINAL: str = "1"
    REDSYS_SECRET_KEY: str = ""
    REDSYS_SANDBOX: bool = True
    REDSYS_CURRENCY: str = "978"

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    @property
    def is_production(self) -> bool:
        """Indica si el entorno es producción (APP_ENV=production)."""
        return self.APP_ENV == "production"

    @property
    def cors_origins_list(self) -> list:
        """Devuelve la lista de orígenes CORS o ``["*"]`` si no hay restricción."""
        if self.CORS_ORIGINS:
            return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]
        return ["*"]

    @property
    def cors_allow_credentials(self) -> bool:
        """Permite credenciales solo con orígenes explícitos (nunca con wildcard)."""
        return bool(self.CORS_ORIGINS and self.CORS_ORIGINS.strip())


settings = Settings()

# mTLS requiere orígenes CORS explícitos en producción: wildcard + mTLS no tiene
# sentido sin clientes identificados (la validación principal está en main.py).
