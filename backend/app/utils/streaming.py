from __future__ import annotations

import csv
import io
from collections.abc import Iterable, Iterator
from datetime import datetime

from app.services.task_domain import TaskRecord


def iter_batches[T](items: Iterable[T], batch_size: int) -> Iterator[list[T]]:
    """Lazy generator yielding bounded chunks without loading the entire iterable into RAM.

    JS/TS comparison: equivalent to an `function*` generator yielding slices.
    Uses Python 3.12 PEP 695 generic type parameter syntax `[T]`.
    """
    if batch_size <= 0:
        raise ValueError("batch_size must be a positive integer.")

    batch: list[T] = []
    for item in items:
        batch.append(item)
        if len(batch) == batch_size:
            yield batch
            batch = []

    if batch:
        yield batch


def iter_overdue_tasks(
    tasks: Iterable[TaskRecord],
    *,
    as_of: datetime | None = None,
) -> Iterator[TaskRecord]:
    """Yield overdue tasks lazily one at a time."""
    for task in tasks:
        if task.is_overdue(as_of):
            yield task


def stream_tasks_csv(tasks: Iterable[TaskRecord]) -> Iterator[str]:
    """Stream tasks as RFC-4180 CSV lines using a generator.

    Foundation for Phase 11 memory-efficient FastAPI `StreamingResponse` exports.
    """
    buffer = io.StringIO()
    writer = csv.writer(buffer)

    headers = ["task_id", "title", "status", "priority", "assignee_id", "due_date", "labels"]
    writer.writerow(headers)
    yield buffer.getvalue()
    buffer.seek(0)
    buffer.truncate(0)

    for task in tasks:
        writer.writerow(
            [
                task.task_id,
                task.title,
                task.status.value,
                task.priority.value,
                task.assignee_id or "",
                task.due_date.isoformat() if task.due_date is not None else "",
                "|".join(task.labels),
            ]
        )
        yield buffer.getvalue()
        buffer.seek(0)
        buffer.truncate(0)
