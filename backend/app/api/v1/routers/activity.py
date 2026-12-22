from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import select

from app.dependencies.auth import CurrentUserDep, get_org_membership
from app.dependencies.common import DBSessionDep, PaginationDep
from app.models.activity import ActivityLog
from app.schemas.common import ApiResponse

router = APIRouter(tags=["Activity & Audit Logs"])


class ActivityDTO(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    actor_id: uuid.UUID | None
    entity_type: str
    entity_id: uuid.UUID
    action: str
    metadata: dict[str, Any]
    created_at: datetime


@router.get(
    "/organizations/{org_id}/activity",
    response_model=ApiResponse[list[ActivityDTO]],
    summary="List organization activity & audit trail",
)
async def list_activity(
    org_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
    pagination: PaginationDep,
    entity_type: str | None = Query(default=None),
) -> ApiResponse[list[ActivityDTO]]:
    await get_org_membership(db, org_id, current_user.id)
    query = select(ActivityLog).where(ActivityLog.organization_id == org_id)
    if entity_type:
        query = query.where(ActivityLog.entity_type == entity_type)

    result = await db.execute(
        query.order_by(ActivityLog.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
    )
    items = [
        ActivityDTO(
            id=row.id,
            organization_id=row.organization_id,
            actor_id=row.actor_id,
            entity_type=row.entity_type,
            entity_id=row.entity_id,
            action=row.action,
            metadata=row.metadata_json,
            created_at=row.created_at,
        )
        for row in result.scalars().all()
    ]
    return ApiResponse(data=items)
