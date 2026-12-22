from __future__ import annotations

import copy
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from types import MappingProxyType
from typing import Any

from app.core.exceptions import BusinessRuleError, ForbiddenError


class TaskStatus(StrEnum):
    """Lifecycle states for a DevTrack task/issue.

    Using StrEnum (Python 3.11+) means members are both Enum instances
    AND plain strings, serializing cleanly to JSON and PostgreSQL VARCHAR/ENUM.
    """

    BACKLOG = "backlog"
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    IN_REVIEW = "in_review"
    DONE = "done"
    CANCELLED = "cancelled"


class TaskPriority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class OrgRole(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"


# Immutable ranking map for sorting priorities without relying on alphabetical order.
PRIORITY_RANK: MappingProxyType[TaskPriority, int] = MappingProxyType(
    {
        TaskPriority.LOW: 1,
        TaskPriority.MEDIUM: 2,
        TaskPriority.HIGH: 3,
        TaskPriority.URGENT: 4,
    }
)

# Valid state machine transitions (dict mapping status -> immutable frozenset).
# Prevents impossible jumps while allowing cancellation or reopening completed work.
ALLOWED_STATUS_TRANSITIONS: MappingProxyType[TaskStatus, frozenset[TaskStatus]] = MappingProxyType(
    {
        TaskStatus.BACKLOG: frozenset({TaskStatus.TODO, TaskStatus.CANCELLED}),
        TaskStatus.TODO: frozenset(
            {TaskStatus.BACKLOG, TaskStatus.IN_PROGRESS, TaskStatus.CANCELLED}
        ),
        TaskStatus.IN_PROGRESS: frozenset(
            {TaskStatus.TODO, TaskStatus.IN_REVIEW, TaskStatus.DONE, TaskStatus.CANCELLED}
        ),
        TaskStatus.IN_REVIEW: frozenset(
            {TaskStatus.IN_PROGRESS, TaskStatus.DONE, TaskStatus.CANCELLED}
        ),
        TaskStatus.DONE: frozenset({TaskStatus.IN_PROGRESS}),
        TaskStatus.CANCELLED: frozenset({TaskStatus.TODO}),
    }
)

TERMINAL_STATUSES: frozenset[TaskStatus] = frozenset({TaskStatus.DONE, TaskStatus.CANCELLED})


@dataclass(frozen=True, slots=True)
class ActorContext:
    """Immutable identity & role of the user performing a domain action."""

    user_id: str
    role: OrgRole
    project_member_ids: frozenset[str]

    @property
    def can_manage_tasks(self) -> bool:
        return self.role in {OrgRole.OWNER, OrgRole.ADMIN, OrgRole.MEMBER}


@dataclass(slots=True)
class TaskRecord:
    """In-memory domain representation of a task used for pure business-rule checks.

    Notice `default_factory` for mutable defaults (`labels`, `metadata`):
    using `labels: list[str] = []` would share the same list across instances!
    """

    task_id: str
    title: str
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    assignee_id: str | None = None
    due_date: datetime | None = None
    completed_at: datetime | None = None
    labels: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def is_terminal(self) -> bool:
        return self.status in TERMINAL_STATUSES

    def is_overdue(self, as_of: datetime | None = None) -> bool:
        """Return True if task has a past due_date and is not completed/cancelled."""
        if self.due_date is None or self.is_terminal:
            return False
        now = as_of or datetime.now(UTC)
        return self.due_date < now

    def __str__(self) -> str:
        return f"[{self.priority.value.upper()}] {self.task_id}: {self.title} ({self.status.value})"


@dataclass(frozen=True, slots=True)
class AuditEntry:
    """Immutable audit log record describing a domain change."""

    actor_id: str
    action: str
    entity_type: str
    entity_id: str
    metadata: dict[str, Any]
    occurred_at: datetime


def normalize_labels(raw_labels: Iterable[str]) -> list[str]:
    """Strip whitespace, lowercase, deduplicate, and sort label names cleanly.

    Demonstrates set & list comprehensions + generator expression.
    """
    cleaned = {label.strip().lower() for label in raw_labels if label and label.strip()}
    return sorted(cleaned)


def snapshot_task(task: TaskRecord) -> dict[str, Any]:
    """Capture a deep copy of mutable task state for safe before/after audit diffing.

    Shallow copy (`dict(task.metadata)` or `{**obj}`) would still share nested lists/dicts!
    `copy.deepcopy` isolates nested structures completely.
    """
    return {
        "status": task.status.value,
        "priority": task.priority.value,
        "assignee_id": task.assignee_id,
        "completed_at": task.completed_at.isoformat() if task.completed_at is not None else None,
        "labels": copy.deepcopy(task.labels),
        "metadata": copy.deepcopy(task.metadata),
    }


def compute_field_diff(before: dict[str, Any], after: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Return only fields whose values changed between two snapshots."""
    all_keys = before.keys() | after.keys()
    return {
        key: {"old": before.get(key), "new": after.get(key)}
        for key in sorted(all_keys)
        if before.get(key) != after.get(key)
    }


def build_audit_entry(
    actor_id: str,
    action: str,
    entity_type: str,
    entity_id: str,
    *tags: str,
    occurred_at: datetime | None = None,
    **metadata: Any,
) -> AuditEntry:
    """Construct an AuditEntry using positional, `*args`, keyword-only, and `**kwargs`.

    JS/TS comparison: combines rest parameters (`...tags`) and an options object.
    """
    combined_meta = dict(metadata)
    if tags:
        combined_meta["tags"] = list(tags)

    return AuditEntry(
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        metadata=combined_meta,
        occurred_at=occurred_at or datetime.now(UTC),
    )


def validate_assignee_membership(
    assignee_id: str | None,
    project_member_ids: frozenset[str],
) -> None:
    """Business rule: a task cannot be assigned to someone outside the project."""
    if assignee_id is not None and assignee_id not in project_member_ids:
        raise BusinessRuleError(
            f"User '{assignee_id}' is not a member of this project.",
            error_code="ASSIGNEE_NOT_PROJECT_MEMBER",
            details={"assignee_id": assignee_id},
        )


def transition_task_status(
    task: TaskRecord,
    new_status: TaskStatus,
    actor: ActorContext,
    *,
    now: datetime | None = None,
) -> tuple[TaskRecord, AuditEntry]:
    """Validate and apply a status transition, maintaining the `completed_at` invariant.

    Returns a tuple of `(updated_task, audit_entry)` so callers get both the
    mutated domain object and the audit event in one atomic step.
    """
    if not actor.can_manage_tasks:
        raise ForbiddenError(
            f"Role '{actor.role.value}' cannot change task status.",
            error_code="INSUFFICIENT_ROLE",
        )

    if task.status == new_status:
        raise BusinessRuleError(
            f"Task is already in status '{new_status.value}'.",
            error_code="INVALID_STATUS_TRANSITION",
        )

    allowed = ALLOWED_STATUS_TRANSITIONS.get(task.status, frozenset())
    if new_status not in allowed:
        allowed_names = sorted(s.value for s in allowed)
        raise BusinessRuleError(
            f"Cannot transition task from '{task.status.value}' to '{new_status.value}'.",
            error_code="INVALID_STATUS_TRANSITION",
            details={"from": task.status.value, "to": new_status.value, "allowed": allowed_names},
        )

    timestamp = now or datetime.now(UTC)
    before = snapshot_task(task)

    task.status = new_status
    if new_status == TaskStatus.DONE:
        task.completed_at = timestamp
    elif before["status"] == TaskStatus.DONE.value:
        # Reopening a completed task clears its completion timestamp.
        task.completed_at = None

    after = snapshot_task(task)
    diff = compute_field_diff(before, after)

    audit = build_audit_entry(
        actor.user_id,
        "task.status_changed",
        "task",
        task.task_id,
        "workflow",
        occurred_at=timestamp,
        changes=diff,
    )
    return task, audit


def assign_task(
    task: TaskRecord,
    assignee_id: str | None,
    actor: ActorContext,
    *,
    now: datetime | None = None,
) -> tuple[TaskRecord, AuditEntry]:
    """Assign or unassign a task after checking role and project membership."""
    if not actor.can_manage_tasks:
        raise ForbiddenError(
            f"Role '{actor.role.value}' cannot assign tasks.",
            error_code="INSUFFICIENT_ROLE",
        )

    validate_assignee_membership(assignee_id, actor.project_member_ids)

    before = snapshot_task(task)
    task.assignee_id = assignee_id
    after = snapshot_task(task)

    audit = build_audit_entry(
        actor.user_id,
        "task.assigned" if assignee_id is not None else "task.unassigned",
        "task",
        task.task_id,
        occurred_at=now or datetime.now(UTC),
        changes=compute_field_diff(before, after),
    )
    return task, audit


def group_tasks_by_status(tasks: Iterable[TaskRecord]) -> dict[TaskStatus, list[TaskRecord]]:
    """Group tasks into buckets keyed by TaskStatus using dictionary initialization."""
    grouped: dict[TaskStatus, list[TaskRecord]] = {status: [] for status in TaskStatus}
    for task in tasks:
        grouped[task.status].append(task)
    return grouped


def sort_tasks_by_priority(
    tasks: Iterable[TaskRecord],
    *,
    descending: bool = True,
) -> list[TaskRecord]:
    """Sort tasks by priority rank, breaking ties with earliest due_date then task_id."""
    max_dt = datetime.max.replace(tzinfo=UTC)
    if descending:
        return sorted(
            tasks,
            key=lambda t: (-PRIORITY_RANK[t.priority], t.due_date or max_dt, t.task_id),
        )
    return sorted(
        tasks,
        key=lambda t: (PRIORITY_RANK[t.priority], t.due_date or max_dt, t.task_id),
    )


def summarize_priority_counts(tasks: Iterable[TaskRecord]) -> dict[str, int]:
    """Count tasks per priority using zip + dict comprehension."""
    task_list = list(tasks)
    priorities = list(TaskPriority)
    counts = [sum(1 for t in task_list if t.priority == p) for p in priorities]
    return {priority.value: count for priority, count in zip(priorities, counts, strict=True)}
