from datetime import UTC, datetime, timedelta

import pytest
from app.core.exceptions import BusinessRuleError, ForbiddenError
from app.services.task_domain import (
    ActorContext,
    OrgRole,
    TaskPriority,
    TaskRecord,
    TaskStatus,
    assign_task,
    build_audit_entry,
    compute_field_diff,
    group_tasks_by_status,
    normalize_labels,
    snapshot_task,
    sort_tasks_by_priority,
    summarize_priority_counts,
    transition_task_status,
)

FIXED_NOW = datetime(2026, 12, 22, 10, 0, tzinfo=UTC)


def make_actor(
    role: OrgRole = OrgRole.MEMBER,
    user_id: str = "u-1",
    members: frozenset[str] = frozenset({"u-1", "u-2"}),
) -> ActorContext:
    return ActorContext(user_id=user_id, role=role, project_member_ids=members)


def test_normalize_labels_deduplicates_and_sorts() -> None:
    raw = ["  Backend ", "api", "BACKEND", "", "   ", "Bug"]
    assert normalize_labels(raw) == ["api", "backend", "bug"]


def test_snapshot_task_uses_deep_copy_for_nested_metadata() -> None:
    task = TaskRecord(
        task_id="DEV-1",
        title="Investigate pool timeout",
        labels=["backend"],
        metadata={"env": {"region": "us-east-1"}},
    )
    snap = snapshot_task(task)

    task.labels.append("urgent")
    task.metadata["env"]["region"] = "eu-west-1"

    assert snap["labels"] == ["backend"]
    assert snap["metadata"]["env"]["region"] == "us-east-1"


def test_compute_field_diff_returns_only_changed_keys() -> None:
    before = {"status": "todo", "priority": "low", "assignee_id": None}
    after = {"status": "in_progress", "priority": "low", "assignee_id": "u-2"}

    assert compute_field_diff(before, after) == {
        "assignee_id": {"old": None, "new": "u-2"},
        "status": {"old": "todo", "new": "in_progress"},
    }


def test_build_audit_entry_combines_args_and_kwargs() -> None:
    entry = build_audit_entry(
        "u-1",
        "task.updated",
        "task",
        "DEV-7",
        "workflow",
        "ui",
        occurred_at=FIXED_NOW,
        reason="sprint triage",
    )
    assert entry.metadata == {"reason": "sprint triage", "tags": ["workflow", "ui"]}
    assert entry.occurred_at == FIXED_NOW


@pytest.mark.parametrize(
    ("start", "target"),
    [
        (TaskStatus.BACKLOG, TaskStatus.TODO),
        (TaskStatus.TODO, TaskStatus.IN_PROGRESS),
        (TaskStatus.IN_PROGRESS, TaskStatus.IN_REVIEW),
        (TaskStatus.IN_REVIEW, TaskStatus.DONE),
        (TaskStatus.IN_PROGRESS, TaskStatus.DONE),
    ],
)
def test_valid_status_transitions_succeed(start: TaskStatus, target: TaskStatus) -> None:
    task = TaskRecord(task_id="DEV-2", title="Implement auth", status=start)
    actor = make_actor()

    updated, audit = transition_task_status(task, target, actor, now=FIXED_NOW)

    assert updated.status == target
    assert audit.action == "task.status_changed"
    if target == TaskStatus.DONE:
        assert updated.completed_at == FIXED_NOW


def test_reopening_done_task_clears_completed_at() -> None:
    task = TaskRecord(
        task_id="DEV-3",
        title="Fix regression",
        status=TaskStatus.DONE,
        completed_at=FIXED_NOW - timedelta(hours=2),
    )
    updated, audit = transition_task_status(
        task, TaskStatus.IN_PROGRESS, make_actor(), now=FIXED_NOW
    )

    assert updated.status == TaskStatus.IN_PROGRESS
    assert updated.completed_at is None
    assert audit.metadata["changes"]["completed_at"]["new"] is None


@pytest.mark.parametrize(
    ("start", "target"),
    [
        (TaskStatus.BACKLOG, TaskStatus.DONE),
        (TaskStatus.TODO, TaskStatus.DONE),
        (TaskStatus.DONE, TaskStatus.BACKLOG),
        (TaskStatus.CANCELLED, TaskStatus.DONE),
    ],
)
def test_invalid_status_transition_raises_business_rule_error(
    start: TaskStatus, target: TaskStatus
) -> None:
    task = TaskRecord(task_id="DEV-4", title="Invalid jump", status=start)
    with pytest.raises(BusinessRuleError) as exc_info:
        transition_task_status(task, target, make_actor(), now=FIXED_NOW)

    assert exc_info.value.error_code == "INVALID_STATUS_TRANSITION"


def test_viewer_cannot_transition_or_assign_task() -> None:
    task = TaskRecord(task_id="DEV-5", title="Protected task")
    viewer = make_actor(role=OrgRole.VIEWER)

    with pytest.raises(ForbiddenError):
        transition_task_status(task, TaskStatus.IN_PROGRESS, viewer, now=FIXED_NOW)

    with pytest.raises(ForbiddenError):
        assign_task(task, "u-1", viewer, now=FIXED_NOW)


def test_assign_task_rejects_non_project_member() -> None:
    task = TaskRecord(task_id="DEV-6", title="Scoped task")
    actor = make_actor(members=frozenset({"u-1", "u-2"}))

    with pytest.raises(BusinessRuleError) as exc_info:
        assign_task(task, "u-999", actor, now=FIXED_NOW)

    assert exc_info.value.error_code == "ASSIGNEE_NOT_PROJECT_MEMBER"


def test_assign_task_allows_member_and_unassign() -> None:
    task = TaskRecord(task_id="DEV-6", title="Scoped task")
    actor = make_actor(members=frozenset({"u-1", "u-2"}))

    updated, audit = assign_task(task, "u-2", actor, now=FIXED_NOW)
    assert updated.assignee_id == "u-2"
    assert audit.action == "task.assigned"

    updated, audit = assign_task(updated, None, actor, now=FIXED_NOW)
    assert updated.assignee_id is None
    assert audit.action == "task.unassigned"


def test_overdue_grouping_sorting_and_counts() -> None:
    tasks = [
        TaskRecord("T-1", "Low task", TaskStatus.TODO, TaskPriority.LOW),
        TaskRecord(
            "T-2",
            "Urgent late",
            TaskStatus.IN_PROGRESS,
            TaskPriority.URGENT,
            due_date=FIXED_NOW - timedelta(days=1),
        ),
        TaskRecord(
            "T-3",
            "High done",
            TaskStatus.DONE,
            TaskPriority.HIGH,
            due_date=FIXED_NOW - timedelta(days=3),
            completed_at=FIXED_NOW - timedelta(days=1),
        ),
    ]

    assert not tasks[0].is_overdue(FIXED_NOW)
    assert tasks[1].is_overdue(FIXED_NOW)
    assert not tasks[2].is_overdue(FIXED_NOW)  # terminal tasks are never overdue

    grouped = group_tasks_by_status(tasks)
    assert len(grouped[TaskStatus.TODO]) == 1
    assert len(grouped[TaskStatus.BACKLOG]) == 0

    ordered = sort_tasks_by_priority(tasks)
    assert [t.task_id for t in ordered] == ["T-2", "T-3", "T-1"]

    counts = summarize_priority_counts(tasks)
    assert counts == {"low": 1, "medium": 0, "high": 1, "urgent": 1}
