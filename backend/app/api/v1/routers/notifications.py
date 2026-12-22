from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import func, select, update

from app.core.exceptions import NotFoundError
from app.dependencies.auth import CurrentUserDep
from app.dependencies.common import DBSessionDep, PaginationDep
from app.models.activity import Notification
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/notifications", tags=["Notifications"])


class NotificationDTO(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID | None
    type: str
    title: str
    message: str
    payload: dict[str, Any]
    is_read: bool
    read_at: datetime | None
    created_at: datetime


@router.get("", response_model=ApiResponse[list[NotificationDTO]], summary="List my notifications")
async def list_notifications(
    db: DBSessionDep,
    current_user: CurrentUserDep,
    pagination: PaginationDep,
    unread_only: bool = Query(default=False),
) -> ApiResponse[list[NotificationDTO]]:
    query = select(Notification).where(Notification.user_id == current_user.id)
    if unread_only:
        query = query.where(Notification.is_read.is_(False))

    result = await db.execute(
        query.order_by(Notification.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
    )
    items = [
        NotificationDTO(
            id=n.id,
            organization_id=n.organization_id,
            type=n.type,
            title=n.title,
            message=n.message,
            payload=n.payload,
            is_read=n.is_read,
            read_at=n.read_at,
            created_at=n.created_at,
        )
        for n in result.scalars().all()
    ]
    unread_count = (
        await db.execute(
            select(func.count(Notification.id)).where(
                Notification.user_id == current_user.id,
                Notification.is_read.is_(False),
            )
        )
    ).scalar_one()
    return ApiResponse(data=items, meta={"unread_count": int(unread_count)})


@router.post(
    "/{notification_id}/read",
    response_model=ApiResponse[dict[str, str]],
    summary="Mark one notification as read",
)
async def mark_read(
    notification_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[dict[str, str]]:
    notification = await db.get(Notification, notification_id)
    if notification is None or notification.user_id != current_user.id:
        raise NotFoundError("Notification not found.", error_code="NOTIFICATION_NOT_FOUND")
    notification.is_read = True
    notification.read_at = datetime.now(UTC)
    await db.commit()
    return ApiResponse(data={"message": "Notification marked as read."})


@router.post(
    "/read-all",
    response_model=ApiResponse[dict[str, str]],
    summary="Mark all notifications as read",
)
async def mark_all_read(
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[dict[str, str]]:
    await db.execute(
        update(Notification)
        .where(Notification.user_id == current_user.id, Notification.is_read.is_(False))
        .values(is_read=True, read_at=datetime.now(UTC))
    )
    await db.commit()
    return ApiResponse(data={"message": "All notifications marked as read."})
