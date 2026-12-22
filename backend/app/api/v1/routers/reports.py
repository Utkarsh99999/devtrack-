from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import and_, func, select
from sqlalchemy.orm import selectinload

from app.dependencies.auth import CurrentUserDep, get_org_membership
from app.dependencies.common import DBSessionDep
from app.models.project import Project
from app.models.task import Task
from app.schemas.common import ApiResponse
from app.services.task_domain import TaskPriority, TaskRecord, TaskStatus
from app.utils.streaming import stream_tasks_csv
from app.workers.celery_app import generate_report_task

router = APIRouter(prefix="/reports", tags=["Reports & CSV Export"])


@router.get(
    "/organizations/{org_id}/projects",
    response_model=ApiResponse[list[dict[str, Any]]],
    summary="Project summary report for an organization",
)
async def project_report(
    org_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[list[dict[str, Any]]]:
    await get_org_membership(db, org_id, current_user.id)
    projects = (
        (await db.execute(select(Project).where(Project.organization_id == org_id))).scalars().all()
    )

    report: list[dict[str, Any]] = []
    for p in projects:
        total = (
            await db.execute(select(func.count(Task.id)).where(Task.project_id == p.id))
        ).scalar_one()
        done = (
            await db.execute(
                select(func.count(Task.id)).where(Task.project_id == p.id, Task.status == "done")
            )
        ).scalar_one()
        report.append(
            {
                "project_id": str(p.id),
                "key": p.key,
                "name": p.name,
                "status": p.status,
                "total_tasks": int(total),
                "completed_tasks": int(done),
                "completion_pct": round((done / total) * 100, 1) if total else 0.0,
            }
        )
    return ApiResponse(data=report)


@router.get(
    "/organizations/{org_id}/tasks/export-csv",
    summary="Stream filtered tasks as CSV (reusing Phase 2 generator)",
)
async def export_tasks_csv(
    org_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
    project_id: uuid.UUID | None = Query(default=None),
    created_after: datetime | None = Query(default=None),
    created_before: datetime | None = Query(default=None),
) -> StreamingResponse:
    await get_org_membership(db, org_id, current_user.id)
    conditions = [Task.organization_id == org_id]
    if project_id:
        conditions.append(Task.project_id == project_id)
    if created_after:
        conditions.append(Task.created_at >= created_after)
    if created_before:
        conditions.append(Task.created_at <= created_before)

    result = await db.execute(
        select(Task)
        .options(selectinload(Task.labels), selectinload(Task.assignee))
        .where(and_(*conditions))
        .order_by(Task.created_at.desc())
    )
    records = [
        TaskRecord(
            task_id=str(t.issue_number),
            title=t.title,
            status=TaskStatus(t.status),
            priority=TaskPriority(t.priority),
            assignee_id=t.assignee.email if t.assignee else None,
            due_date=t.due_date,
            labels=[lbl.name for lbl in t.labels],
        )
        for t in result.scalars().all()
    ]

    return StreamingResponse(
        stream_tasks_csv(records),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="devtrack-tasks.csv"'},
    )


@router.post(
    "/organizations/{org_id}/tasks/export-async",
    response_model=ApiResponse[dict[str, str]],
    summary="Queue a background report generation job via Celery & Redis",
)
async def queue_async_report(
    org_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[dict[str, str]]:
    await get_org_membership(db, org_id, current_user.id)
    async_result = generate_report_task.delay(str(org_id), str(current_user.id))
    return ApiResponse(
        data={
            "job_id": str(async_result.id),
            "status": "queued",
            "message": "Report generation queued in Celery worker.",
        }
    )
