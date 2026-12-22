from fastapi import APIRouter, Depends, Response, status
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.logging import request_id_ctx
from app.db.session import get_db
from app.schemas.common import ApiResponse, AppInfoResponse, ReadinessResponse

router = APIRouter(tags=["System"])


@router.get("/health", summary="Liveness probe")
async def liveness() -> dict[str, str | None]:
    """Confirms the FastAPI process is running and able to respond."""
    return {
        "status": "ok",
        "request_id": request_id_ctx.get(),
    }


@router.get(
    "/health/ready",
    response_model=ReadinessResponse,
    summary="Readiness probe (PostgreSQL + Redis)",
)
async def readiness(
    response: Response,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ReadinessResponse:
    """Checks live connectivity to PostgreSQL and Redis before accepting traffic."""
    checks: dict[str, str] = {}

    try:
        await db.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception as exc:
        checks["database"] = f"error: {type(exc).__name__}"

    redis_client = Redis.from_url(settings.redis_url, socket_connect_timeout=2)
    try:
        await redis_client.ping()
        checks["redis"] = "ok"
    except Exception as exc:
        checks["redis"] = f"error: {type(exc).__name__}"
    finally:
        await redis_client.aclose()

    all_ok = all(value == "ok" for value in checks.values())
    if not all_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return ReadinessResponse(
        status="ready" if all_ok else "degraded",
        checks=checks,
        request_id=request_id_ctx.get(),
    )


@router.get(
    "/api/v1/info",
    response_model=ApiResponse[AppInfoResponse],
    summary="Application metadata",
)
async def app_info(settings: Settings = Depends(get_settings)) -> ApiResponse[AppInfoResponse]:
    """Returns basic application metadata for the frontend connection check."""
    return ApiResponse(
        data=AppInfoResponse(
            name=settings.app_name,
            version=settings.app_version,
            environment=settings.environment,
            api_prefix=settings.api_v1_prefix,
            phase="Phase 1 – Architecture & Foundation",
            request_id=request_id_ctx.get(),
        )
    )
