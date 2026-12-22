from __future__ import annotations

import base64
import uuid
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Query, status
from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import selectinload

from app.core.exceptions import BadRequestError, NotFoundError
from app.dependencies.auth import (
    CurrentUserDep,
    ensure_org_role,
    get_org_membership,
    get_project_with_access,
)
from app.dependencies.common import DBSessionDep, PaginationDep
from app.models.project import Project, ProjectMember
from app.models.task import Label, Task
from app.schemas.common import ApiResponse
from app.schemas.task import LabelDTO, TaskCreateRequest, TaskDTO, TaskUpdateRequest
from app.services.audit import create_notification, record_activity
from app.services.task_domain import (
    ActorContext,
    OrgRole,
    TaskRecord,
    TaskStatus,
    transition_task_status,
    validate_assignee_membership,
)

router = APIRouter(tags=["Tasks"])


def _encode_cursor(created_at: datetime, task_id: uuid.UUID) -> str:
    raw = f"{created_at.isoformat()}|{task_id}"
    return base64.urlsafe_b64encode(raw.encode("utf-8")).decode("ascii")


def _decode_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    try:
        decoded = base64.urlsafe_b64decode(cursor.encode("ascii")).decode("utf-8")
        ts_str, id_str = decoded.split("|", 1)
        return datetime.fromisoformat(ts_str), uuid.UUID(id_str)
    except Exception as exc:
        raise BadRequestError("Invalid pagination cursor.", error_code="INVALID_CURSOR") from exc


def _to_task_dto(task: Task, project_key: str) -> TaskDTO:
    return TaskDTO(
        id=task.id,
        project_id=task.project_id,
        organization_id=task.organization_id,
        issue_number=task.issue_number,
        issue_key=f"{project_key}-{task.issue_number}",
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        assignee_id=task.assignee_id,
        assignee_name=task.assignee.full_name if task.assignee else None,
        reporter_id=task.reporter_id,
        due_date=task.due_date,
        completed_at=task.completed_at,
        labels=[LabelDTO.model_validate(lbl) for lbl in task.labels],
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


async def _resolve_labels(
    db: DBSessionDep,
    organization_id: uuid.UUID,
    label_names: list[str],
) -> list[Label]:
    if not label_names:
        return []
    existing_result = await db.execute(
        select(Label).where(
            Label.organization_id == organization_id,
            Label.name.in_(label_names),
        )
    )
    existing_map = {lbl.name: lbl for lbl in existing_result.scalars().all()}
    resolved: list[Label] = []
    for name in label_names:
        lbl = existing_map.get(name)
        if lbl is None:
            lbl = Label(organization_id=organization_id, name=name, color_hex="#6366f1")
            db.add(lbl)
            await db.flush()
        resolved.append(lbl)
    return resolved


async def _get_project_member_ids(db: DBSessionDep, project_id: uuid.UUID) -> frozenset[str]:
    rows = (
        (
            await db.execute(
                select(ProjectMember.user_id).where(ProjectMember.project_id == project_id)
            )
        )
        .scalars()
        .all()
    )
    return frozenset(str(uid) for uid in rows)


@router.get(
    "/projects/{project_id}/tasks",
    response_model=ApiResponse[list[TaskDTO]],
    summary="List, filter, sort & paginate project tasks (offset OR cursor pagination)",
)
async def list_tasks(
    project_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
    pagination: PaginationDep,
    status_filter: str | None = Query(default=None, alias="status"),
    priority: str | None = Query(default=None),
    assignee_id: uuid.UUID | None = Query(default=None),
    due_before: datetime | None = Query(default=None),
    due_after: datetime | None = Query(default=None),
    search: str | None = Query(default=None, max_length=120),
    sort_by: Literal["created_at", "priority", "due_date"] = Query(default="created_at"),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
    cursor: str | None = Query(default=None, description="Opaque cursor for keyset pagination"),
) -> ApiResponse[list[TaskDTO]]:
    project, _membership, _is_pm = await get_project_with_access(db, project_id, current_user.id)

    conditions = [Task.project_id == project_id]
    if status_filter:
        conditions.append(Task.status == status_filter)
    if priority:
        conditions.append(Task.priority == priority)
    if assignee_id:
        conditions.append(Task.assignee_id == assignee_id)
    if due_before:
        conditions.append(Task.due_date <= due_before)
    if due_after:
        conditions.append(Task.due_date >= due_after)
    if search:
        conditions.append(Task.title.ilike(f"%{search.strip()}%"))

    total = (await db.execute(select(func.count(Task.id)).where(and_(*conditions)))).scalar_one()

    query = (
        select(Task)
        .options(selectinload(Task.labels), selectinload(Task.assignee))
        .where(and_(*conditions))
    )

    if cursor:
        cursor_dt, cursor_id = _decode_cursor(cursor)
        if sort_order == "desc":
            query = query.where(
                or_(
                    Task.created_at < cursor_dt,
                    and_(Task.created_at == cursor_dt, Task.id < cursor_id),
                )
            )
        else:
            query = query.where(
                or_(
                    Task.created_at > cursor_dt,
                    and_(Task.created_at == cursor_dt, Task.id > cursor_id),
                )
            )
        order_col = Task.created_at.desc() if sort_order == "desc" else Task.created_at.asc()
        id_col = Task.id.desc() if sort_order == "desc" else Task.id.asc()
        rows = (
            (await db.execute(query.order_by(order_col, id_col).limit(pagination.limit + 1)))
            .scalars()
            .all()
        )
        has_more = len(rows) > pagination.limit
        page_rows = rows[: pagination.limit]
        next_cursor = (
            _encode_cursor(page_rows[-1].created_at, page_rows[-1].id)
            if has_more and page_rows
            else None
        )
        return ApiResponse(
            data=[_to_task_dto(t, project.key) for t in page_rows],
            meta={
                "total": total,
                "mode": "cursor",
                "next_cursor": next_cursor,
                "has_more": has_more,
            },
        )

    if sort_by == "priority":
        rank_expr = case(
            (Task.priority == "urgent", 4),
            (Task.priority == "high", 3),
            (Task.priority == "medium", 2),
            else_=1,
        )
        order_expr = rank_expr.desc() if sort_order == "desc" else rank_expr.asc()
    elif sort_by == "due_date":
        order_expr = (
            Task.due_date.desc().nullslast()
            if sort_order == "desc"
            else Task.due_date.asc().nullslast()
        )
    else:
        order_expr = Task.created_at.desc() if sort_order == "desc" else Task.created_at.asc()

    result = await db.execute(
        query.order_by(order_expr, Task.id.desc()).offset(pagination.offset).limit(pagination.limit)
    )
    rows = result.scalars().all()
    next_cursor = _encode_cursor(rows[-1].created_at, rows[-1].id) if rows else None
    return ApiResponse(
        data=[_to_task_dto(t, project.key) for t in rows],
        meta={
            "total": total,
            "mode": "offset",
            "page": pagination.page,
            "page_size": pagination.page_size,
            "next_cursor": next_cursor,
        },
    )


@router.post(
    "/projects/{project_id}/tasks",
    response_model=ApiResponse[TaskDTO],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new task inside a project",
)
async def create_task(
    project_id: uuid.UUID,
    payload: TaskCreateRequest,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[TaskDTO]:
    project, _membership, _is_pm = await get_project_with_access(db, project_id, current_user.id)
    await ensure_org_role(
        db, project.organization_id, current_user.id, {"owner", "admin", "member"}
    )

    member_ids = await _get_project_member_ids(db, project_id)
    if payload.assignee_id is not None:
        validate_assignee_membership(str(payload.assignee_id), member_ids)

    max_issue = (
        await db.execute(
            select(func.coalesce(func.max(Task.issue_number), 0)).where(
                Task.project_id == project_id
            )
        )
    ).scalar_one()

    labels = await _resolve_labels(db, project.organization_id, payload.labels)
    now = datetime.now(UTC)
    task = Task(
        project_id=project_id,
        organization_id=project.organization_id,
        issue_number=int(max_issue) + 1,
        title=payload.title,
        description=payload.description,
        status=payload.status.value,
        priority=payload.priority.value,
        assignee_id=payload.assignee_id,
        reporter_id=current_user.id,
        due_date=payload.due_date,
        completed_at=now if payload.status == TaskStatus.DONE else None,
        labels=labels,
    )
    db.add(task)
    await db.flush()

    await record_activity(
        db,
        organization_id=project.organization_id,
        actor_id=current_user.id,
        entity_type="task",
        entity_id=task.id,
        action="task.created",
        metadata={"issue_key": f"{project.key}-{task.issue_number}", "title": task.title},
    )
    if task.assignee_id is not None and task.assignee_id != current_user.id:
        await create_notification(
            db,
            user_id=task.assignee_id,
            organization_id=project.organization_id,
            notification_type="task_assigned",
            title=f"Assigned: {project.key}-{task.issue_number}",
            message=f"{current_user.full_name} assigned you '{task.title}'.",
            payload={"task_id": str(task.id), "project_id": str(project_id)},
        )

    await db.commit()
    loaded = (
        await db.execute(
            select(Task)
            .options(selectinload(Task.labels), selectinload(Task.assignee))
            .where(Task.id == task.id)
        )
    ).scalar_one()
    return ApiResponse(data=_to_task_dto(loaded, project.key))


@router.get("/tasks/{task_id}", response_model=ApiResponse[TaskDTO], summary="Get task by ID")
async def get_task(
    task_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[TaskDTO]:
    result = await db.execute(
        select(Task)
        .options(selectinload(Task.labels), selectinload(Task.assignee))
        .where(Task.id == task_id)
    )
    task = result.scalar_one_or_none()
    if task is None:
        raise NotFoundError("Task not found.", error_code="TASK_NOT_FOUND")
    await get_org_membership(db, task.organization_id, current_user.id)
    project = await db.get(Project, task.project_id)
    assert project is not None
    return ApiResponse(data=_to_task_dto(task, project.key))


@router.patch("/tasks/{task_id}", response_model=ApiResponse[TaskDTO], summary="Update a task")
async def update_task(
    task_id: uuid.UUID,
    payload: TaskUpdateRequest,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[TaskDTO]:
    result = await db.execute(
        select(Task)
        .options(selectinload(Task.labels), selectinload(Task.assignee))
        .where(Task.id == task_id)
    )
    task = result.scalar_one_or_none()
    if task is None:
        raise NotFoundError("Task not found.", error_code="TASK_NOT_FOUND")

    membership = await ensure_org_role(
        db, task.organization_id, current_user.id, {"owner", "admin", "member"}
    )
    project = await db.get(Project, task.project_id)
    assert project is not None

    member_ids = await _get_project_member_ids(db, task.project_id)
    changes: dict[str, object] = {}

    if payload.title is not None and payload.title != task.title:
        changes["title"] = {"old": task.title, "new": payload.title}
        task.title = payload.title
    if payload.description is not None:
        task.description = payload.description
    if payload.priority is not None and payload.priority.value != task.priority:
        changes["priority"] = {"old": task.priority, "new": payload.priority.value}
        task.priority = payload.priority.value
    if payload.due_date is not None:
        task.due_date = payload.due_date

    if payload.clear_assignee:
        task.assignee_id = None
        changes["assignee_id"] = "cleared"
    elif payload.assignee_id is not None and payload.assignee_id != task.assignee_id:
        validate_assignee_membership(str(payload.assignee_id), member_ids)
        task.assignee_id = payload.assignee_id
        changes["assignee_id"] = str(payload.assignee_id)
        if payload.assignee_id != current_user.id:
            await create_notification(
                db,
                user_id=payload.assignee_id,
                organization_id=task.organization_id,
                notification_type="task_assigned",
                title=f"Assigned: {project.key}-{task.issue_number}",
                message=f"{current_user.full_name} assigned you '{task.title}'.",
                payload={"task_id": str(task.id), "project_id": str(project.id)},
            )

    if payload.status is not None and payload.status.value != task.status:
        # Reuse our Phase 2 domain state machine & completion timestamp invariant!
        domain_record = TaskRecord(
            task_id=f"{project.key}-{task.issue_number}",
            title=task.title,
            status=TaskStatus(task.status),
            completed_at=task.completed_at,
        )
        actor = ActorContext(
            user_id=str(current_user.id),
            role=OrgRole(membership.role),
            project_member_ids=member_ids,
        )
        updated_record, audit_entry = transition_task_status(domain_record, payload.status, actor)
        task.status = updated_record.status.value
        task.completed_at = updated_record.completed_at
        changes["status"] = audit_entry.metadata.get("changes", {})

    if payload.labels is not None:
        task.labels = await _resolve_labels(db, task.organization_id, payload.labels)

    await record_activity(
        db,
        organization_id=task.organization_id,
        actor_id=current_user.id,
        entity_type="task",
        entity_id=task.id,
        action="task.updated",
        metadata=changes,
    )
    await db.commit()
    loaded = (
        await db.execute(
            select(Task)
            .options(selectinload(Task.labels), selectinload(Task.assignee))
            .where(Task.id == task.id)
        )
    ).scalar_one()
    return ApiResponse(data=_to_task_dto(loaded, project.key))


@router.delete(
    "/tasks/{task_id}",
    response_model=ApiResponse[dict[str, str]],
    summary="Delete a task",
)
async def delete_task(
    task_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[dict[str, str]]:
    task = await db.get(Task, task_id)
    if task is None:
        raise NotFoundError("Task not found.", error_code="TASK_NOT_FOUND")
    await ensure_org_role(db, task.organization_id, current_user.id, {"owner", "admin", "member"})

    await record_activity(
        db,
        organization_id=task.organization_id,
        actor_id=current_user.id,
        entity_type="task",
        entity_id=task.id,
        action="task.deleted",
        metadata={"title": task.title},
    )
    await db.delete(task)
    await db.commit()
    return ApiResponse(data={"message": "Task deleted."})
