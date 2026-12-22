from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.services.task_domain import OrgRole, TaskPriority, TaskStatus, normalize_labels


class TaskTransitionPreviewRequest(BaseModel):
    """Pydantic v2 request DTO demonstrating field & model validators."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    task_id: str = Field(..., min_length=2, max_length=32, examples=["DEV-42"])
    title: str = Field(..., min_length=3, max_length=160, examples=["Add refresh token rotation"])
    current_status: TaskStatus = Field(..., examples=[TaskStatus.IN_PROGRESS])
    target_status: TaskStatus = Field(..., examples=[TaskStatus.DONE])
    actor_id: str = Field(..., min_length=1, max_length=64, examples=["u-1"])
    actor_role: OrgRole = Field(..., examples=[OrgRole.MEMBER])
    project_member_ids: list[str] = Field(default_factory=list, examples=[["u-1", "u-2"]])
    assignee_id: str | None = Field(default=None, examples=["u-2"])
    completed_at: datetime | None = Field(default=None)
    labels: list[str] = Field(default_factory=list, examples=[[" Backend ", "API", "api"]])

    @field_validator("labels")
    @classmethod
    def clean_labels(cls, value: list[str]) -> list[str]:
        return normalize_labels(value)

    @field_validator("task_id")
    @classmethod
    def uppercase_task_id(cls, value: str) -> str:
        return value.upper()

    @model_validator(mode="after")
    def validate_completed_at_consistency(self) -> TaskTransitionPreviewRequest:
        if self.current_status == TaskStatus.DONE and self.completed_at is None:
            raise ValueError("A task currently in 'done' status must include completed_at.")
        return self


class AuditEntryDTO(BaseModel):
    actor_id: str
    action: str
    entity_type: str
    entity_id: str
    metadata: dict[str, Any]
    occurred_at: datetime


class TaskTransitionPreviewResponse(BaseModel):
    task_id: str
    previous_status: TaskStatus
    new_status: TaskStatus
    assignee_id: str | None
    completed_at: datetime | None
    labels: list[str]
    audit: AuditEntryDTO


class PrioritySortItem(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    task_id: str = Field(..., min_length=1, max_length=32)
    title: str = Field(..., min_length=1, max_length=160)
    priority: TaskPriority
    status: TaskStatus = TaskStatus.TODO
    due_date: datetime | None = None


class PrioritySortRequest(BaseModel):
    tasks: list[PrioritySortItem] = Field(..., min_length=1, max_length=100)
    descending: bool = True


class PrioritySortResponse(BaseModel):
    ordered_task_ids: list[str]
    priority_counts: dict[str, int]
    page: int
    page_size: int
    total: int
    items: list[PrioritySortItem]
