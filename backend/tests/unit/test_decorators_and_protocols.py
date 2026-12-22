from datetime import UTC, datetime, timedelta

import pytest
from app.core.exceptions import ForbiddenError
from app.services.task_domain import (
    ActorContext,
    OrgRole,
    TaskPriority,
    TaskRecord,
    TaskStatus,
    build_audit_entry,
)
from app.utils.decorators import log_execution, require_roles
from app.utils.protocols import (
    AsyncOperationTimer,
    AuditWriter,
    InAppNotificationChannel,
    InMemoryAuditWriter,
    NotificationChannel,
    NotificationMessage,
    OperationTimer,
)
from app.utils.streaming import iter_batches, iter_overdue_tasks, stream_tasks_csv

NOW = datetime(2026, 12, 22, 10, 0, tzinfo=UTC)


def test_log_execution_preserves_metadata_for_sync_function() -> None:
    @log_execution
    def add_numbers(a: int, b: int) -> int:
        """Add two integers."""
        return a + b

    assert add_numbers(2, 3) == 5
    assert add_numbers.__name__ == "add_numbers"
    assert add_numbers.__doc__ == "Add two integers."


async def test_log_execution_works_with_async_function() -> None:
    @log_execution
    async def fetch_value(x: str) -> str:
        return x.upper()

    assert await fetch_value("devtrack") == "DEVTRACK"


def test_require_roles_allows_authorized_and_blocks_unauthorized() -> None:
    @require_roles(OrgRole.OWNER, OrgRole.ADMIN)
    def archive_project(project_id: str, *, actor: ActorContext) -> str:
        return f"archived:{project_id}:{actor.user_id}"

    admin = ActorContext("u-1", OrgRole.ADMIN, frozenset({"u-1"}))
    member = ActorContext("u-2", OrgRole.MEMBER, frozenset({"u-2"}))

    assert archive_project("p-1", actor=admin) == "archived:p-1:u-1"

    with pytest.raises(ForbiddenError) as exc_info:
        archive_project("p-1", actor=member)
    assert exc_info.value.error_code == "INSUFFICIENT_ROLE"


def test_protocol_structural_typing_and_abc_contract() -> None:
    writer = InMemoryAuditWriter()
    assert isinstance(writer, AuditWriter)

    entry = build_audit_entry("u-1", "task.created", "task", "T-1", occurred_at=NOW)
    writer.record(entry)
    assert len(writer.entries) == 1

    with pytest.raises(TypeError):
        NotificationChannel()  # type: ignore[abstract]

    channel = InAppNotificationChannel()
    msg = NotificationMessage(recipient_id="u-2", subject="Assigned", body="You have a task.")
    assert channel.send(msg) is True
    assert channel.sent == [msg]


def test_operation_timer_records_failure_without_swallowing_exception() -> None:
    timer = OperationTimer("failing_op")
    with pytest.raises(RuntimeError, match="boom"), timer:
        raise RuntimeError("boom")

    assert timer.succeeded is False
    assert timer.elapsed_ms >= 0


async def test_async_operation_timer_records_success() -> None:
    async with AsyncOperationTimer("async_op") as timer:
        value = 42

    assert value == 42
    assert timer.succeeded is True
    assert timer.elapsed_ms >= 0


def test_iter_batches_and_invalid_batch_size() -> None:
    assert list(iter_batches([1, 2, 3, 4, 5], batch_size=2)) == [[1, 2], [3, 4], [5]]

    with pytest.raises(ValueError):
        list(iter_batches([1, 2], batch_size=0))


def test_iter_overdue_and_stream_tasks_csv() -> None:
    tasks = [
        TaskRecord(
            task_id="DEV-1",
            title="Past due",
            status=TaskStatus.IN_PROGRESS,
            priority=TaskPriority.HIGH,
            assignee_id="u-1",
            due_date=NOW - timedelta(days=2),
            labels=["backend", "bug"],
        ),
        TaskRecord(
            task_id="DEV-2",
            title="Future task",
            status=TaskStatus.TODO,
            priority=TaskPriority.LOW,
            due_date=NOW + timedelta(days=2),
        ),
    ]

    overdue = list(iter_overdue_tasks(tasks, as_of=NOW))
    assert [t.task_id for t in overdue] == ["DEV-1"]

    lines = list(stream_tasks_csv(tasks))
    assert len(lines) == 3  # header + 2 rows
    assert "task_id,title,status,priority,assignee_id,due_date,labels" in lines[0]
    assert "DEV-1,Past due,in_progress,high,u-1" in lines[1]
    assert "backend|bug" in lines[1]
