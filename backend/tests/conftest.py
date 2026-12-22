import os
from collections.abc import AsyncGenerator

# Provide safe test-only environment defaults before importing app settings.
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production-use-0000")
os.environ.setdefault(
    "DATABASE_URL", "postgresql+asyncpg://devtrack:test@localhost:5432/devtrack_test"
)
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ.setdefault("CELERY_BROKER_URL", "redis://localhost:6379/14")
os.environ.setdefault("CELERY_RESULT_BACKEND", "redis://localhost:6379/13")

import pytest
from app.core.config import get_settings
from app.main import create_app
from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def client(monkeypatch: pytest.MonkeyPatch) -> AsyncGenerator[AsyncClient, None]:
    """Yield an async HTTPX test client bound directly to the FastAPI ASGI app."""
    monkeypatch.setenv("ENVIRONMENT", "test")
    get_settings.cache_clear()
    app = create_app()
    transport = ASGITransport(app=app)
    try:
        async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
            yield async_client
    finally:
        get_settings.cache_clear()
