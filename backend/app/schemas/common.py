from typing import Any

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any = None
    request_id: str | None = None


class ErrorResponse(BaseModel):
    success: bool = False
    error: ErrorDetail


class ApiResponse[T](BaseModel):
    """Consistent success response envelope across DevTrack endpoints.

    Uses Python 3.12 PEP 695 generic syntax (`class ApiResponse[T]`).
    JS/TS comparison: directly mirrors `interface ApiResponse<T>`.
    """

    success: bool = True
    data: T
    meta: dict[str, Any] = Field(default_factory=dict)


class OffsetPageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    total_pages: int


class AppInfoResponse(BaseModel):
    name: str
    version: str
    environment: str
    api_prefix: str
    phase: str
    request_id: str | None = None


class ReadinessResponse(BaseModel):
    status: str
    checks: dict[str, str]
    request_id: str | None = None
