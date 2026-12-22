from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, status
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.dependencies.auth import (
    CurrentUserDep,
    ensure_org_role,
    get_org_membership,
    get_project_with_access,
)
from app.dependencies.common import DBSessionDep
from app.models.organization import OrganizationMember
from app.models.project import Project, ProjectMember
from app.models.task import Task
from app.schemas.common import ApiResponse
from app.schemas.project import (
    ProjectCreateRequest,
    ProjectDTO,
    ProjectMemberAddRequest,
    ProjectMemberDTO,
    ProjectStatsDTO,
    ProjectUpdateRequest,
)
from app.services.audit import record_activity

router = APIRouter(tags=["Projects"])


@router.get(
    "/organizations/{org_id}/projects",
    response_model=ApiResponse[list[ProjectDTO]],
    summary="List projects in an organization",
)
async def list_projects(
    org_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
    include_archived: bool = False,
) -> ApiResponse[list[ProjectDTO]]:
    await get_org_membership(db, org_id, current_user.id)
    query = select(Project).where(Project.organization_id == org_id)
    if not include_archived:
        query = query.where(Project.status == "active")
    result = await db.execute(query.order_by(Project.created_at.desc()))
    return ApiResponse(data=[ProjectDTO.model_validate(p) for p in result.scalars().all()])


@router.post(
    "/organizations/{org_id}/projects",
    response_model=ApiResponse[ProjectDTO],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project",
)
async def create_project(
    org_id: uuid.UUID,
    payload: ProjectCreateRequest,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[ProjectDTO]:
    await ensure_org_role(db, org_id, current_user.id, {"owner", "admin", "member"})
    exists = (
        await db.execute(
            select(Project.id).where(Project.organization_id == org_id, Project.key == payload.key)
        )
    ).scalar_one_or_none()
    if exists is not None:
        raise ConflictError(
            f"Project key '{payload.key}' already exists in this organization.",
            error_code="PROJECT_KEY_EXISTS",
        )

    now = datetime.now(UTC)
    project = Project(
        organization_id=org_id,
        key=payload.key,
        name=payload.name,
        description=payload.description,
        status="active",
        settings=payload.settings,
        created_by_id=current_user.id,
    )
    db.add(project)
    await db.flush()

    # Creator automatically joins as project lead so they can be assigned tasks.
    db.add(
        ProjectMember(
            project_id=project.id,
            user_id=current_user.id,
            role="lead",
            added_at=now,
        )
    )
    await record_activity(
        db,
        organization_id=org_id,
        actor_id=current_user.id,
        entity_type="project",
        entity_id=project.id,
        action="project.created",
        metadata={"key": project.key, "name": project.name},
    )
    await db.commit()
    await db.refresh(project)
    return ApiResponse(data=ProjectDTO.model_validate(project))


@router.get(
    "/projects/{project_id}",
    response_model=ApiResponse[ProjectDTO],
    summary="Get project by ID",
)
async def get_project(
    project_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[ProjectDTO]:
    project, _membership, _is_pm = await get_project_with_access(db, project_id, current_user.id)
    return ApiResponse(data=ProjectDTO.model_validate(project))


@router.patch(
    "/projects/{project_id}",
    response_model=ApiResponse[ProjectDTO],
    summary="Update project details or settings",
)
async def update_project(
    project_id: uuid.UUID,
    payload: ProjectUpdateRequest,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[ProjectDTO]:
    project, membership, _is_pm = await get_project_with_access(db, project_id, current_user.id)
    if membership.role not in {"owner", "admin", "member"}:
        await ensure_org_role(
            db, project.organization_id, current_user.id, {"owner", "admin", "member"}
        )

    if payload.name is not None:
        project.name = payload.name
    if payload.description is not None:
        project.description = payload.description
    if payload.settings is not None:
        project.settings = payload.settings

    await record_activity(
        db,
        organization_id=project.organization_id,
        actor_id=current_user.id,
        entity_type="project",
        entity_id=project.id,
        action="project.updated",
        metadata={"name": project.name},
    )
    await db.commit()
    await db.refresh(project)
    return ApiResponse(data=ProjectDTO.model_validate(project))


@router.post(
    "/projects/{project_id}/archive",
    response_model=ApiResponse[ProjectDTO],
    summary="Archive a project (preserves historical tasks & audit trail)",
)
async def archive_project(
    project_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[ProjectDTO]:
    project, _membership, _is_pm = await get_project_with_access(db, project_id, current_user.id)
    await ensure_org_role(db, project.organization_id, current_user.id, {"owner", "admin"})

    project.status = "archived"
    project.archived_at = datetime.now(UTC)
    await record_activity(
        db,
        organization_id=project.organization_id,
        actor_id=current_user.id,
        entity_type="project",
        entity_id=project.id,
        action="project.archived",
    )
    await db.commit()
    await db.refresh(project)
    return ApiResponse(data=ProjectDTO.model_validate(project))


@router.delete(
    "/projects/{project_id}",
    response_model=ApiResponse[dict[str, str]],
    summary="Delete a project (blocked if active tasks remain unless force=true)",
)
async def delete_project(
    project_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
    force: bool = False,
) -> ApiResponse[dict[str, str]]:
    project, _membership, _is_pm = await get_project_with_access(db, project_id, current_user.id)
    await ensure_org_role(db, project.organization_id, current_user.id, {"owner", "admin"})

    task_count = (
        await db.execute(select(func.count(Task.id)).where(Task.project_id == project_id))
    ).scalar_one()
    if task_count > 0 and not force:
        raise BadRequestError(
            f"Project has {task_count} task(s). Archive it or pass ?force=true to delete.",
            error_code="PROJECT_HAS_TASKS",
            details={"task_count": task_count},
        )

    await record_activity(
        db,
        organization_id=project.organization_id,
        actor_id=current_user.id,
        entity_type="project",
        entity_id=project.id,
        action="project.deleted",
        metadata={"key": project.key, "deleted_tasks": task_count},
    )
    await db.delete(project)
    await db.commit()
    return ApiResponse(data={"message": "Project deleted."})


@router.get(
    "/projects/{project_id}/members",
    response_model=ApiResponse[list[ProjectMemberDTO]],
    summary="List project team members",
)
async def list_project_members(
    project_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[list[ProjectMemberDTO]]:
    await get_project_with_access(db, project_id, current_user.id)
    result = await db.execute(
        select(ProjectMember)
        .options(selectinload(ProjectMember.user))
        .where(ProjectMember.project_id == project_id)
        .order_by(ProjectMember.added_at.asc())
    )
    items = [
        ProjectMemberDTO(
            user_id=pm.user_id,
            email=pm.user.email,
            full_name=pm.user.full_name,
            role=pm.role,
            added_at=pm.added_at,
        )
        for pm in result.scalars().all()
    ]
    return ApiResponse(data=items)


@router.post(
    "/projects/{project_id}/members",
    response_model=ApiResponse[dict[str, str]],
    status_code=status.HTTP_201_CREATED,
    summary="Assign an organization member to the project",
)
async def add_project_member(
    project_id: uuid.UUID,
    payload: ProjectMemberAddRequest,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[dict[str, str]]:
    project, _membership, _is_pm = await get_project_with_access(db, project_id, current_user.id)
    await ensure_org_role(
        db, project.organization_id, current_user.id, {"owner", "admin", "member"}
    )

    # Target user must belong to the same organization.
    org_member = (
        await db.execute(
            select(OrganizationMember.id).where(
                OrganizationMember.organization_id == project.organization_id,
                OrganizationMember.user_id == payload.user_id,
            )
        )
    ).scalar_one_or_none()
    if org_member is None:
        raise BadRequestError(
            "User must be an organization member before joining a project.",
            error_code="USER_NOT_ORG_MEMBER",
        )

    existing = (
        await db.execute(
            select(ProjectMember.id).where(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == payload.user_id,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError(
            "User is already a member of this project.", error_code="ALREADY_PROJECT_MEMBER"
        )

    db.add(
        ProjectMember(
            project_id=project_id,
            user_id=payload.user_id,
            role=payload.role,
            added_at=datetime.now(UTC),
        )
    )
    await record_activity(
        db,
        organization_id=project.organization_id,
        actor_id=current_user.id,
        entity_type="project_member",
        entity_id=project_id,
        action="project.member_added",
        metadata={"user_id": str(payload.user_id), "role": payload.role},
    )
    await db.commit()
    return ApiResponse(data={"message": "Member added to project."})


@router.delete(
    "/projects/{project_id}/members/{member_user_id}",
    response_model=ApiResponse[dict[str, str]],
    summary="Remove a member from a project",
)
async def remove_project_member(
    project_id: uuid.UUID,
    member_user_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[dict[str, str]]:
    project, _membership, _is_pm = await get_project_with_access(db, project_id, current_user.id)
    await ensure_org_role(db, project.organization_id, current_user.id, {"owner", "admin"})

    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == member_user_id,
        )
    )
    pm = result.scalar_one_or_none()
    if pm is None:
        raise NotFoundError("Project member not found.", error_code="PROJECT_MEMBER_NOT_FOUND")

    await db.delete(pm)
    await db.commit()
    return ApiResponse(data={"message": "Member removed from project."})


@router.get(
    "/projects/{project_id}/stats",
    response_model=ApiResponse[ProjectStatsDTO],
    summary="Project task statistics using SQL aggregations",
)
async def project_stats(
    project_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[ProjectStatsDTO]:
    await get_project_with_access(db, project_id, current_user.id)
    now = datetime.now(UTC)

    status_rows = (
        await db.execute(
            select(Task.status, func.count(Task.id))
            .where(Task.project_id == project_id)
            .group_by(Task.status)
        )
    ).all()
    by_status = {row[0]: int(row[1]) for row in status_rows}

    priority_rows = (
        await db.execute(
            select(Task.priority, func.count(Task.id))
            .where(Task.project_id == project_id)
            .group_by(Task.priority)
        )
    ).all()
    by_priority = {row[0]: int(row[1]) for row in priority_rows}

    overdue_count = (
        await db.execute(
            select(func.count(Task.id)).where(
                Task.project_id == project_id,
                Task.due_date < now,
                Task.status.notin_(["done", "cancelled"]),
            )
        )
    ).scalar_one()

    total = sum(by_status.values())
    completed = by_status.get("done", 0)
    pending = total - completed - by_status.get("cancelled", 0)

    return ApiResponse(
        data=ProjectStatsDTO(
            project_id=project_id,
            total_tasks=total,
            pending_tasks=pending,
            completed_tasks=completed,
            overdue_tasks=int(overdue_count),
            by_status=by_status,
            by_priority=by_priority,
        )
    )
