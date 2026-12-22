from __future__ import annotations

from fastapi import APIRouter

from app.dependencies.common import PaginationDep, RequestContextDep
from app.schemas.common import ApiResponse, ErrorResponse
from app.schemas.task_workflow import (
    AuditEntryDTO,
    PrioritySortItem,
    PrioritySortRequest,
    PrioritySortResponse,
    TaskTransitionPreviewRequest,
    TaskTransitionPreviewResponse,
)
from app.services.task_domain import (
    ActorContext,
    TaskRecord,
    sort_tasks_by_priority,
    summarize_priority_counts,
    transition_task_status,
    validate_assignee_membership,
)

router = APIRouter(prefix="/workflow", tags=["Workflow Rules (Phase 3)"])


@router.post(
    "/tasks/validate-transition",
    response_model=ApiResponse[TaskTransitionPreviewResponse],
    responses={
        403: {"model": ErrorResponse, "description": "Actor role cannot modify tasks"},
        422: {
            "model": ErrorResponse,
            "description": "Validation error or business rule violation",
        },
    },
    summary="Validate a task status transition & assignee membership",
)
async def validate_transition(
    payload: TaskTransitionPreviewRequest,
    ctx: RequestContextDep,
) -> ApiResponse[TaskTransitionPreviewResponse]:
    """Demonstrates Pydantic v2 validation + Dependency Injection + Domain Rules."""
    member_ids = frozenset(payload.project_member_ids)
    validate_assignee_membership(payload.assignee_id, member_ids)

    actor = ActorContext(
        user_id=payload.actor_id,
        role=payload.actor_role,
        project_member_ids=member_ids,
    )
    task = TaskRecord(
        task_id=payload.task_id,
        title=payload.title,
        status=payload.current_status,
        assignee_id=payload.assignee_id,
        completed_at=payload.completed_at,
        labels=payload.labels,
    )

    updated, audit = transition_task_status(task, payload.target_status, actor)

    return ApiResponse(
        data=TaskTransitionPreviewResponse(
            task_id=updated.task_id,
            previous_status=payload.current_status,
            new_status=updated.status,
            assignee_id=updated.assignee_id,
            completed_at=updated.completed_at,
            labels=updated.labels,
            audit=AuditEntryDTO(
                actor_id=audit.actor_id,
                action=audit.action,
                entity_type=audit.entity_type,
                entity_id=audit.entity_id,
                metadata=audit.metadata,
                occurred_at=audit.occurred_at,
            ),
        ),
        meta={"request_id": ctx.request_id, "environment": ctx.environment},
    )


@router.post(
    "/tasks/sort-by-priority",
    response_model=ApiResponse[PrioritySortResponse],
    summary="Sort tasks by priority with reusable PaginationDep",
)
async def sort_by_priority(
    payload: PrioritySortRequest,
    pagination: PaginationDep,
    ctx: RequestContextDep,
) -> ApiResponse[PrioritySortResponse]:
    """Demonstrates composed FastAPI query dependencies (`?page=&page_size=`)."""
    records = [
        TaskRecord(
            task_id=item.task_id,
            title=item.title,
            status=item.status,
            priority=item.priority,
            due_date=item.due_date,
        )
        for item in payload.tasks
    ]

    ordered = sort_tasks_by_priority(records, descending=payload.descending)
    total = len(ordered)
    page_slice = ordered[pagination.offset : pagination.offset + pagination.limit]

    items = [
        PrioritySortItem(
            task_id=t.task_id,
            title=t.title,
            priority=t.priority,
            status=t.status,
            due_date=t.due_date,
        )
        for t in page_slice
    ]

    return ApiResponse(
        data=PrioritySortResponse(
            ordered_task_ids=[t.task_id for t in ordered],
            priority_counts=summarize_priority_counts(records),
            page=pagination.page,
            page_size=pagination.page_size,
            total=total,
            items=items,
        ),
        meta={"request_id": ctx.request_id},
    )
