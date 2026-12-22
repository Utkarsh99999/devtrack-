from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.logging import request_id_ctx
from app.db.session import get_db

# Reusable Annotated type aliases — cleaner than repeating `= Depends(...)` everywhere.
# JS/TS comparison: similar to NestJS parameter decorators + DI tokens.
SettingsDep = Annotated[Settings, Depends(get_settings)]
DBSessionDep = Annotated[AsyncSession, Depends(get_db)]


@dataclass(frozen=True, slots=True)
class PaginationParams:
    """Validated offset pagination parameters shared across list endpoints."""

    page: int
    page_size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


def get_pagination_params(
    page: Annotated[int, Query(ge=1, description="1-based page number")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="Items per page (1–100)")] = 20,
) -> PaginationParams:
    """FastAPI dependency parsing and bounding `?page=&page_size=` query params."""
    return PaginationParams(page=page, page_size=page_size)


PaginationDep = Annotated[PaginationParams, Depends(get_pagination_params)]


@dataclass(frozen=True, slots=True)
class RequestContext:
    """Lightweight per-request metadata injected into route handlers."""

    request_id: str | None
    environment: str


def get_request_context(settings: SettingsDep) -> RequestContext:
    """Compose dependencies: depends on `SettingsDep` and reads `ContextVar`."""
    return RequestContext(
        request_id=request_id_ctx.get(),
        environment=settings.environment,
    )


RequestContextDep = Annotated[RequestContext, Depends(get_request_context)]
