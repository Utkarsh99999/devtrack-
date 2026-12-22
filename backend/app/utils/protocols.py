from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from types import TracebackType
from typing import Protocol, runtime_checkable

from app.services.task_domain import AuditEntry


@runtime_checkable
class AuditWriter(Protocol):
    """Structural interface (like a TypeScript `interface`).

    Any class implementing `record(entry: AuditEntry) -> None` satisfies this Protocol
    without explicitly inheriting from it.
    """

    def record(self, entry: AuditEntry) -> None: ...


class InMemoryAuditWriter:
    """Does NOT inherit from AuditWriter, yet passes `isinstance(writer, AuditWriter)`."""

    def __init__(self) -> None:
        self.entries: list[AuditEntry] = []

    def record(self, entry: AuditEntry) -> None:
        self.entries.append(entry)


@dataclass(frozen=True, slots=True)
class NotificationMessage:
    recipient_id: str
    subject: str
    body: str


class NotificationChannel(ABC):
    """Abstract Base Class (nominal inheritance) for notification adapters.

    Concrete subclasses (Email, In-App, Webhook) MUST implement `_dispatch`.
    The base class shares validation & formatting logic in `send`.
    """

    channel_name: str = "generic"

    def send(self, message: NotificationMessage) -> bool:
        if not message.recipient_id or not message.subject.strip():
            raise ValueError("Notification requires both recipient_id and non-empty subject.")
        return self._dispatch(message)

    @abstractmethod
    def _dispatch(self, message: NotificationMessage) -> bool:
        """Send a validated notification through the underlying provider."""


class InAppNotificationChannel(NotificationChannel):
    """In-memory implementation used for local testing before Celery/DB integration."""

    channel_name = "in_app"

    def __init__(self) -> None:
        self.sent: list[NotificationMessage] = []

    def _dispatch(self, message: NotificationMessage) -> bool:
        self.sent.append(message)
        return True


class OperationTimer:
    """Custom synchronous context manager (`with OperationTimer() as timer:`).

    Guarantees `elapsed_ms` is recorded even when the `with` block raises an error.
    """

    def __init__(self, label: str) -> None:
        self.label = label
        self._start: float = 0.0
        self.elapsed_ms: float = 0.0
        self.succeeded: bool = False

    def __enter__(self) -> OperationTimer:
        self._start = time.perf_counter()
        self.succeeded = False
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> bool:
        self.elapsed_ms = (time.perf_counter() - self._start) * 1000
        self.succeeded = exc_type is None
        # Returning False ensures any exception is NOT swallowed.
        return False


class AsyncOperationTimer:
    """Custom asynchronous context manager (`async with AsyncOperationTimer('x') as t:`)."""

    def __init__(self, label: str) -> None:
        self.label = label
        self._start: float = 0.0
        self.elapsed_ms: float = 0.0
        self.succeeded: bool = False

    async def __aenter__(self) -> AsyncOperationTimer:
        self._start = time.perf_counter()
        self.succeeded = False
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> bool:
        self.elapsed_ms = (time.perf_counter() - self._start) * 1000
        self.succeeded = exc_type is None
        return False
