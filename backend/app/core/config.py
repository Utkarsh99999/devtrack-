from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application configuration loaded from environment variables / .env.

    JS/TS comparison: combines `dotenv` + `zod` schema validation in one class.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "DevTrack API"
    app_version: str = "0.1.0"
    environment: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:4200"])

    # Security (overridden via env; never commit real secrets)
    secret_key: str = Field(..., min_length=16)
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    jwt_algorithm: str = "HS256"

    # Database
    database_url: str
    db_pool_size: int = 10
    db_max_overflow: int = 20

    # Redis & Celery
    redis_url: str
    celery_broker_url: str
    celery_result_backend: str

    # Storage
    storage_backend: Literal["local"] = "local"
    upload_dir: str = "./storage/uploads"
    max_upload_size_mb: int = 10


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings singleton so `.env` is parsed once per process.

    In pytest, call `get_settings.cache_clear()` or override via FastAPI dependency overrides.
    """
    return Settings()  # type: ignore[call-arg]
