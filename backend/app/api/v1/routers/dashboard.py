from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import func, select

from app.dependencies.auth import CurrentUserDep, get_org_membership
from app.dependencies.common import DBSessionDep
from app.models.activity import ActivityLog
from app.models.project import Project
from app.models.task import Task
from app.models.user import User
from app.schemas.common import ApiResponse

router = APIRouter(tags=["Dashboard & Analytics"])


class ProductivityItem(BaseModel):
    user_id: uuid.UUID
    full_name: str
    completed_tasks: int


class DashboardSummaryDTO(BaseModel):
    total_projects: int
    total_tasks: int
    pending_tasks: int
    completed_tasks: int
    overdue_tasks: int
    tasks_by_status: dict[str, int]
    tasks_by_priority: dict[str, int]
    team_productivity: list[ProductivityItem]
    recent_activity: list[dict[str, Any]]


@router.get(
    "/organizations/{org_id}/dashboard",
    response_model=ApiResponse[DashboardSummaryDTO],
    summary="Organization dashboard metrics via SQL aggregations",
)
async def get_dashboard(
    org_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[DashboardSummaryDTO]:
    await get_org_membership(db, org_id, current_user.id)
    now = datetime.now(UTC)

    total_projects = (
        await db.execute(
            select(func.count(Project.id)).where(
                Project.organization_id == org_id,
                Project.status == "active",
            )
        )
    ).scalar_one()

    status_rows = (
        await db.execute(
            select(Task.status, func.count(Task.id))
            .where(Task.organization_id == org_id)
            .group_by(Task.status)
        )
    ).all()
    by_status = {row[0]: int(row[1]) for row in status_rows}

    priority_rows = (
        await db.execute(
            select(Task.priority, func.count(Task.id))
            .where(Task.organization_id == org_id)
            .group_by(Task.priority)
        )
    ).all()
    by_priority = {row[0]: int(row[1]) for row in priority_rows}

    overdue_tasks = (
        await db.execute(
            select(func.count(Task.id)).where(
                Task.organization_id == org_id,
                Task.due_date < now,
                Task.status.notin_(["done", "cancelled"]),
            )
        )
    ).scalar_one()

    prod_rows = (
        await db.execute(
            select(User.id, User.full_name, func.count(Task.id))
            .join(Task, Task.assignee_id == User.id)
            .where(Task.organization_id == org_id, Task.status == "done")
            .group_by(User.id, User.full_name)
            .order_by(func.count(Task.id).desc())
            .limit(10)
        )
    ).all()
    productivity = [
        ProductivityItem(user_id=r[0], full_name=r[1], completed_tasks=int(r[2])) for r in prod_rows
    ]

    activity_rows = (
        (
            await db.execute(
                select(ActivityLog)
                .where(ActivityLog.organization_id == org_id)
                .order_by(ActivityLog.created_at.desc())
                .limit(10)
            )
        )
        .scalars()
        .all()
    )
    recent_activity = [
        {
            "id": str(a.id),
            "action": a.action,
            "entity_type": a.entity_type,
            "entity_id": str(a.entity_id),
            "metadata": a.metadata_json,
            "created_at": a.created_at.isoformat(),
        }
        for a in activity_rows
    ]

    total_tasks = sum(by_status.values())
    completed_tasks = by_status.get("done", 0)
    pending_tasks = total_tasks - completed_tasks - by_status.get("cancelled", 0)

    return ApiResponse(
        data=DashboardSummaryDTO(
            total_projects=int(total_projects),
            total_tasks=total_tasks,
            pending_tasks=pending_tasks,
            completed_tasks=completed_tasks,
            overdue_tasks=int(overdue_tasks),
            tasks_by_status=by_status,
            tasks_by_priority=by_priority,
            team_productivity=productivity,
            recent_activity=recent_activity,
        )
    )
