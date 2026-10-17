from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "Iglesia Belen API"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"

    database_url: str = "postgresql+asyncpg://belen:belen@localhost:5432/iglesia_belen"
    redis_url: str = "redis://localhost:6379/0"

    jwt_secret_key: str = "change-me-in-prod"
    jwt_algorithm: str = "HS256"
    access_token_expires_minutes: int = 15
    refresh_token_expires_days: int = 7

    # Administrador de emergencia definido en .env (sin fila en `usuarios`).
    # Si ambos valores estan vacios, el login via .env queda deshabilitado.
    # El usuario resultante obtiene el permiso comodin "*" (acceso total).
    admin_email: str = ""
    admin_password: str = ""

    smtp_host: str = "localhost"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "no-reply@iglesiabelen.org"

    storage_path: str = "./storage"
    signed_url_secret: str = "change-me-in-prod"
    signed_url_ttl_hours: int = 24

    cors_origins: list[str] = ["http://localhost:5173"]

    timezone: str = "America/Managua"

    @field_validator("database_url", mode="before")
    @classmethod
    def _normalizar_database_url(cls, v: str) -> str:
        """Acepta los formatos que entregan los PaaS (Railway expone
        `postgres://` / `postgresql://` sin driver) y los convierte al
        dialecto asyncpg que usa SQLAlchemy."""
        if isinstance(v, str):
            if v.startswith("postgres://"):
                return "postgresql+asyncpg://" + v.removeprefix("postgres://")
            if v.startswith("postgresql://"):
                return "postgresql+asyncpg://" + v.removeprefix("postgresql://")
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()
