from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.services.task_domain import TaskPriority, TaskStatus, normalize_labels


class LabelDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    color_hex: str


class TaskCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(..., min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    assignee_id: uuid.UUID | None = None
    due_date: datetime | None = None
    labels: list[str] = Field(default_factory=list)

    @field_validator("labels")
    @classmethod
    def clean_labels(cls, value: list[str]) -> list[str]:
        return normalize_labels(value)


class TaskUpdateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    assignee_id: uuid.UUID | None = None
    clear_assignee: bool = False
    due_date: datetime | None = None
    labels: list[str] | None = None

    @field_validator("labels")
    @classmethod
    def clean_labels(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return normalize_labels(value)


class TaskDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    organization_id: uuid.UUID
    issue_number: int
    issue_key: str = ""
    title: str
    description: str | None = None
    status: str
    priority: str
    assignee_id: uuid.UUID | None = None
    assignee_name: str | None = None
    reporter_id: uuid.UUID | None = None
    due_date: datetime | None = None
    completed_at: datetime | None = None
    labels: list[LabelDTO] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class CommentCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    body: str = Field(..., min_length=1, max_length=3000)


class CommentUpdateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    body: str = Field(..., min_length=1, max_length=3000)


class CommentDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    task_id: uuid.UUID
    author_id: uuid.UUID | None = None
    author_name: str | None = None
    body: str
    is_edited: bool
    created_at: datetime
    updated_at: datetime


class AttachmentDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    task_id: uuid.UUID
    uploaded_by_id: uuid.UUID | None = None
    original_filename: str
    content_type: str
    size_bytes: int
    created_at: datetime
