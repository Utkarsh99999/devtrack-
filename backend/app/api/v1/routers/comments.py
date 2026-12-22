from __future__ import annotations

import uuid

from fastapi import APIRouter, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.exceptions import ForbiddenError, NotFoundError
from app.dependencies.auth import CurrentUserDep, ensure_org_role, get_org_membership
from app.dependencies.common import DBSessionDep
from app.models.task import Task, TaskComment
from app.schemas.common import ApiResponse
from app.schemas.task import CommentCreateRequest, CommentDTO, CommentUpdateRequest
from app.services.audit import create_notification, record_activity

router = APIRouter(tags=["Comments"])


def _to_comment_dto(c: TaskComment) -> CommentDTO:
    return CommentDTO(
        id=c.id,
        task_id=c.task_id,
        author_id=c.author_id,
        author_name=c.author.full_name if c.author else None,
        body=c.body,
        is_edited=c.is_edited,
        created_at=c.created_at,
        updated_at=c.updated_at,
    )


@router.get(
    "/tasks/{task_id}/comments",
    response_model=ApiResponse[list[CommentDTO]],
    summary="List task comments",
)
async def list_comments(
    task_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[list[CommentDTO]]:
    task = await db.get(Task, task_id)
    if task is None:
        raise NotFoundError("Task not found.", error_code="TASK_NOT_FOUND")
    await get_org_membership(db, task.organization_id, current_user.id)

    result = await db.execute(
        select(TaskComment)
        .options(selectinload(TaskComment.author))
        .where(TaskComment.task_id == task_id)
        .order_by(TaskComment.created_at.asc())
    )
    return ApiResponse(data=[_to_comment_dto(c) for c in result.scalars().all()])


@router.post(
    "/tasks/{task_id}/comments",
    response_model=ApiResponse[CommentDTO],
    status_code=status.HTTP_201_CREATED,
    summary="Add a comment to a task",
)
async def create_comment(
    task_id: uuid.UUID,
    payload: CommentCreateRequest,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[CommentDTO]:
    task = await db.get(Task, task_id)
    if task is None:
        raise NotFoundError("Task not found.", error_code="TASK_NOT_FOUND")
    await ensure_org_role(db, task.organization_id, current_user.id, {"owner", "admin", "member"})

    comment = TaskComment(task_id=task_id, author_id=current_user.id, body=payload.body)
    db.add(comment)
    await db.flush()

    await record_activity(
        db,
        organization_id=task.organization_id,
        actor_id=current_user.id,
        entity_type="comment",
        entity_id=comment.id,
        action="comment.created",
        metadata={"task_id": str(task_id)},
    )
    if task.assignee_id is not None and task.assignee_id != current_user.id:
        await create_notification(
            db,
            user_id=task.assignee_id,
            organization_id=task.organization_id,
            notification_type="task_commented",
            title="New comment on assigned task",
            message=f"{current_user.full_name} commented on '{task.title}'.",
            payload={"task_id": str(task.id), "comment_id": str(comment.id)},
        )

    await db.commit()
    loaded = (
        await db.execute(
            select(TaskComment)
            .options(selectinload(TaskComment.author))
            .where(TaskComment.id == comment.id)
        )
    ).scalar_one()
    return ApiResponse(data=_to_comment_dto(loaded))


@router.patch(
    "/comments/{comment_id}",
    response_model=ApiResponse[CommentDTO],
    summary="Edit own comment",
)
async def update_comment(
    comment_id: uuid.UUID,
    payload: CommentUpdateRequest,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[CommentDTO]:
    result = await db.execute(
        select(TaskComment)
        .options(selectinload(TaskComment.author))
        .where(TaskComment.id == comment_id)
    )
    comment = result.scalar_one_or_none()
    if comment is None:
        raise NotFoundError("Comment not found.", error_code="COMMENT_NOT_FOUND")
    task = await db.get(Task, comment.task_id)
    assert task is not None
    await get_org_membership(db, task.organization_id, current_user.id)

    if comment.author_id != current_user.id:
        raise ForbiddenError(
            "Only the comment author can edit this comment.", error_code="NOT_AUTHOR"
        )

    comment.body = payload.body
    comment.is_edited = True
    await db.commit()
    await db.refresh(comment)
    return ApiResponse(data=_to_comment_dto(comment))


@router.delete(
    "/comments/{comment_id}",
    response_model=ApiResponse[dict[str, str]],
    summary="Delete a comment (author or org owner/admin)",
)
async def delete_comment(
    comment_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[dict[str, str]]:
    comment = await db.get(TaskComment, comment_id)
    if comment is None:
        raise NotFoundError("Comment not found.", error_code="COMMENT_NOT_FOUND")
    task = await db.get(Task, comment.task_id)
    assert task is not None
    membership = await get_org_membership(db, task.organization_id, current_user.id)

    if comment.author_id != current_user.id and membership.role not in {"owner", "admin"}:
        raise ForbiddenError("Not authorized to delete this comment.", error_code="FORBIDDEN")

    await db.delete(comment)
    await db.commit()
    return ApiResponse(data={"message": "Comment deleted."})
