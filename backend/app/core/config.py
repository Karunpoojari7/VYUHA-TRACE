"""Application configuration using Pydantic Settings v2."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized configuration loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "VYUHA TRACE"
    APP_ENV: Literal["development", "testing", "production"] = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    HOST: str = "0.0.0.0"
    PORT: int = 8000
    ALLOWED_ORIGINS: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:8000",
            "http://127.0.0.1:8000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    )

    # Database — Async (FastAPI) and Sync (Celery) are strictly separated
    DATABASE_URL_ASYNC: str = "postgresql+asyncpg://vyuha_user:changeme@localhost:5432/vyuha_trace"
    DATABASE_URL_SYNC: str = "postgresql+psycopg://vyuha_user:changeme@localhost:5432/vyuha_trace"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_ECHO: bool = False

    # Redis & Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    CELERY_TASK_ALWAYS_EAGER: bool = False

    # Authentication & JWT
    JWT_SECRET_KEY: str = "dev-only-insecure-jwt-secret-change-in-production-000000000000"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Separate cryptographic keys for encryption-at-rest and HMAC-SHA256 fingerprinting
    ENCRYPTION_KEY: str = "dev-only-insecure-encryption-key-32b"
    HMAC_KEY: str = "dev-only-insecure-hmac-key-change-in-production-000000000000"

    # Ollama (Optional local AI inference)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"
    OLLAMA_TIMEOUT_SECONDS: float = 30.0

    # GeoIP (Optional MaxMind GeoLite2 database path)
    GEOIP_DB_PATH: str | None = None

    # Rate Limiting
    RATE_LIMIT_DEFAULT: str = "60/minute"
    RATE_LIMIT_AUTH: str = "10/minute"
    RATE_LIMIT_OSINT: str = "20/minute"

    # Outbound HTTP / SSRF Protection
    OUTBOUND_HTTP_TIMEOUT_SECONDS: float = 10.0
    OUTBOUND_HTTP_MAX_BYTES: int = 2 * 1024 * 1024
    OUTBOUND_HTTP_ALLOWED_PORTS: list[int] = Field(default_factory=lambda: [80, 443])
    OUTBOUND_HTTP_MAX_REDIRECTS: int = 3

    # Retention (days)
    LOCATION_RETENTION_DAYS: int = 30
    OSINT_RETENTION_DAYS: int = 90


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
