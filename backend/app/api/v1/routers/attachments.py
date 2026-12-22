from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path

import anyio
from fastapi import APIRouter, File, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select

from app.core.exceptions import BadRequestError, NotFoundError
from app.dependencies.auth import CurrentUserDep, ensure_org_role, get_org_membership
from app.dependencies.common import DBSessionDep, SettingsDep
from app.models.task import Task, TaskAttachment
from app.schemas.common import ApiResponse
from app.schemas.task import AttachmentDTO

router = APIRouter(tags=["Attachments"])

ALLOWED_CONTENT_TYPES = {
    "image/png",
    "image/jpeg",
    "image/webp",
    "application/pdf",
    "text/plain",
    "text/csv",
    "application/json",
    "application/zip",
}


@router.get(
    "/tasks/{task_id}/attachments",
    response_model=ApiResponse[list[AttachmentDTO]],
    summary="List task attachments",
)
async def list_attachments(
    task_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[list[AttachmentDTO]]:
    task = await db.get(Task, task_id)
    if task is None:
        raise NotFoundError("Task not found.", error_code="TASK_NOT_FOUND")
    await get_org_membership(db, task.organization_id, current_user.id)

    result = await db.execute(
        select(TaskAttachment)
        .where(TaskAttachment.task_id == task_id)
        .order_by(TaskAttachment.created_at.desc())
    )
    return ApiResponse(data=[AttachmentDTO.model_validate(a) for a in result.scalars().all()])


@router.post(
    "/tasks/{task_id}/attachments",
    response_model=ApiResponse[AttachmentDTO],
    status_code=status.HTTP_201_CREATED,
    summary="Upload an attachment (validated type & size, stored locally)",
)
async def upload_attachment(
    task_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
    settings: SettingsDep,
    file: UploadFile = File(...),
) -> ApiResponse[AttachmentDTO]:
    task = await db.get(Task, task_id)
    if task is None:
        raise NotFoundError("Task not found.", error_code="TASK_NOT_FOUND")
    await ensure_org_role(db, task.organization_id, current_user.id, {"owner", "admin", "member"})

    content_type = file.content_type or "application/octet-stream"
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise BadRequestError(
            f"File type '{content_type}' is not allowed.",
            error_code="UNSUPPORTED_FILE_TYPE",
            details={"allowed": sorted(ALLOWED_CONTENT_TYPES)},
        )

    data = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(data) == 0:
        raise BadRequestError("Uploaded file is empty.", error_code="EMPTY_FILE")
    if len(data) > max_bytes:
        raise BadRequestError(
            f"File exceeds max size of {settings.max_upload_size_mb}MB.",
            error_code="FILE_TOO_LARGE",
        )

    upload_root = Path(settings.upload_dir)
    safe_suffix = Path(file.filename or "file").suffix[:16]
    storage_key = f"{uuid.uuid4().hex}{safe_suffix}"
    target_path = upload_root / storage_key

    def _write_file() -> None:
        upload_root.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(data)

    await anyio.to_thread.run_sync(_write_file)

    attachment = TaskAttachment(
        task_id=task_id,
        uploaded_by_id=current_user.id,
        original_filename=Path(file.filename or "upload").name[:255],
        storage_key=storage_key,
        content_type=content_type,
        size_bytes=len(data),
        created_at=datetime.now(UTC),
    )
    db.add(attachment)
    await db.commit()
    await db.refresh(attachment)
    return ApiResponse(data=AttachmentDTO.model_validate(attachment))


@router.get(
    "/attachments/{attachment_id}/download",
    summary="Download an attachment (authorized org members only)",
)
async def download_attachment(
    attachment_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
    settings: SettingsDep,
) -> FileResponse:
    attachment = await db.get(TaskAttachment, attachment_id)
    if attachment is None:
        raise NotFoundError("Attachment not found.", error_code="ATTACHMENT_NOT_FOUND")
    task = await db.get(Task, attachment.task_id)
    assert task is not None
    await get_org_membership(db, task.organization_id, current_user.id)

    file_path = Path(settings.upload_dir) / attachment.storage_key
    if not file_path.is_file():
        raise NotFoundError("Stored file missing on disk.", error_code="FILE_MISSING")

    return FileResponse(
        path=str(file_path),
        media_type=attachment.content_type,
        filename=attachment.original_filename,
    )


@router.delete(
    "/attachments/{attachment_id}",
    response_model=ApiResponse[dict[str, str]],
    summary="Delete an attachment",
)
async def delete_attachment(
    attachment_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
    settings: SettingsDep,
) -> ApiResponse[dict[str, str]]:
    attachment = await db.get(TaskAttachment, attachment_id)
    if attachment is None:
        raise NotFoundError("Attachment not found.", error_code="ATTACHMENT_NOT_FOUND")
    task = await db.get(Task, attachment.task_id)
    assert task is not None
    await ensure_org_role(db, task.organization_id, current_user.id, {"owner", "admin", "member"})

    file_path = Path(settings.upload_dir) / attachment.storage_key
    if file_path.is_file():
        file_path.unlink()

    await db.delete(attachment)
    await db.commit()
    return ApiResponse(data={"message": "Attachment deleted."})
