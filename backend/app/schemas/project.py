from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProjectCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    key: str = Field(..., min_length=2, max_length=16, pattern=r"^[A-Za-z0-9]+$")
    name: str = Field(..., min_length=2, max_length=140)
    description: str | None = Field(default=None, max_length=1000)
    settings: dict[str, Any] = Field(default_factory=dict)

    @field_validator("key")
    @classmethod
    def uppercase_key(cls, value: str) -> str:
        return value.upper()


class ProjectUpdateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str | None = Field(default=None, min_length=2, max_length=140)
    description: str | None = Field(default=None, max_length=1000)
    settings: dict[str, Any] | None = None


class ProjectMemberAddRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: uuid.UUID
    role: Literal["lead", "member", "viewer"] = "member"


class ProjectDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    key: str
    name: str
    description: str | None = None
    status: str
    settings: dict[str, Any]
    created_by_id: uuid.UUID | None = None
    archived_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class ProjectMemberDTO(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str
    role: str
    added_at: datetime


class ProjectStatsDTO(BaseModel):
    project_id: uuid.UUID
    total_tasks: int
    pending_tasks: int
    completed_tasks: int
    overdue_tasks: int
    by_status: dict[str, int]
    by_priority: dict[str, int]
