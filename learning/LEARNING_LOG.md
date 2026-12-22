# Learning Log

## Entry 1 — Phase 1: Project Architecture & Skeleton
- **Date**: 2026-12-21
- **Built**:
  - Complete system architecture, 14-table ER diagram, ADR log, API guide, roadmap, and concept tracker.
  - Runnable FastAPI backend foundation (`config.py`, `logging.py`, `exceptions.py`, `request_id.py`, `session.py`, `common.py`, `health.py`, `celery_app.py`, Alembic async config, pytest skeleton).
  - Docker Compose configuration for PostgreSQL 16, Redis 7, FastAPI, Celery worker, and Celery beat.
  - Angular 17 standalone frontend shell wired to `/api/v1/info` and `/health/ready`.
- **Key Decisions**:
  - Kept `devtrack/` isolated inside `MyProtfolio/` so the existing React portfolio stays untouched.
  - Chose Docker Compose for Python 3.12 + Postgres + Redis + Celery since local Windows PATH has no Python runtime yet.
- **Next Practical Exercise for You**:
  - Trace a request to `GET /api/v1/info` from Angular's `SystemHealthService` -> `RequestIDMiddleware` -> `health.py` -> `ApiResponse[AppInfo]`.
  - Add a new field (e.g. `docs_url`) to `AppInfo` schema and return it from `get_settings()`.

## Entry 2 — Phase 2: Python Fundamentals & Advanced OOP Through Real Domain Logic
- **Date**: 2026-12-22
- **Built**:
  - `backend/app/services/task_domain.py`: `StrEnum` states, immutable `MappingProxyType` transition map, `TaskRecord`/`ActorContext`/`AuditEntry` dataclasses, deep-copy snapshot diffing, `*args`/`**kwargs` audit builder, assignee membership & role rules, `completed_at` invariant, grouping/sorting/priority counts.
  - `backend/app/utils/decorators.py`: sync/async `@log_execution` & `@require_roles` closure factory with `ParamSpec` & `@functools.wraps`.
  - `backend/app/utils/protocols.py`: `AuditWriter` (`Protocol`), `NotificationChannel` (`ABC`), `OperationTimer` & `AsyncOperationTimer` context managers.
  - `backend/app/utils/streaming.py`: PEP 695 generic `iter_batches[T]`, `iter_overdue_tasks`, and `stream_tasks_csv` generators.
  - Unit test suites in `tests/unit/test_task_domain.py` and `tests/unit/test_decorators_and_protocols.py`.
- **Verification Note**: Docker Desktop daemon is still stopped, so `pytest` and `ruff` have not been executed yet.
- **Practical Exercise for You**:
  - Add a `validate_due_date_not_in_past()` rule in `task_domain.py` that raises `BusinessRuleError` when creating a new non-terminal task with a past `due_date`, and cover it with a `@pytest.mark.parametrize` test.

## Entry 3 — Phases 1 & 2 Verified Live + Phase 3 FastAPI Core Complete
- **Date**: 2026-12-22
- **Fixed during live verification**:
  - `app/main.py`: switched HTTP exception handler to `starlette.exceptions.HTTPException` so unmatched 404 routes use our standard error envelope; updated `HTTP_422_UNPROCESSABLE_CONTENT`.
  - `pyproject.toml`: bumped `redis>=6.1.0,<8.0.0` for Kombu 5.7 compatibility (`CELERY_PING: pong`).
  - `tests/conftest.py`: used `monkeypatch.setenv("ENVIRONMENT", "test")` to override container `.env`.
  - `app/schemas/common.py` & `app/utils/decorators.py`: updated to Python 3.12 PEP 695 generic syntax (`class ApiResponse[T]`, `def log_execution[**P, R]`) — `ruff check app tests` now passes with 0 warnings.
- **Built (Phase 3)**:
  - `app/dependencies/common.py`: `SettingsDep`, `DBSessionDep`, `PaginationDep`, `RequestContextDep`.
  - `app/schemas/task_workflow.py`: strict Pydantic v2 DTOs with `ConfigDict`, `@field_validator`, `@model_validator`.
  - `app/api/v1/routers/workflow.py`: interactive workflow validation endpoints wired into `api_v1_router`.
  - `tests/api/test_workflow.py`: 6 new API tests (36/36 total passing in 0.84s).
  - Updated Postman collection with Phase 3 requests.
- **Practical Exercise for You**:
  - Add a `sort_order: Literal["asc", "desc"] = "desc"` query param to `get_pagination_params` (or a new `SortDep`) and expose it in `/api/v1/workflow/tasks/sort-by-priority`.

## Entry 4 — Core Platform Complete (Phases 4–12)
- **Date**: 2026-12-22
- **Built**:
  - 14-table PostgreSQL schema + Alembic migration `f38186d8abe3_initial_schema.py` + `scripts/seed.py` (demo org `Acme Engineering`, `owner/admin/dev/viewer@devtrack.local`, password `Password123!`).
  - Full REST API routers: `auth`, `users`, `organizations`, `projects`, `tasks` (offset + cursor pagination), `comments`, `attachments` (threadpool file I/O), `activity`, `dashboard` (SQL aggregations), `notifications`, `reports` (streaming CSV + Celery async job), `workflow`.
  - Complete Angular 17 standalone frontend with JWT `authInterceptor` (auto refresh rotation), `authGuard`/`guestGuard`, and 11 working views including Kanban board, task details, comments, attachments, notifications, reports & CSV download.
  - End-to-end integration test `tests/integration/test_full_flow.py` — **37/37 pytest tests passing** against real PostgreSQL + Redis!
- **Phase 13 Note**: AI/RAG/MCP remains intentionally unstarted pending real LLM/vector DB credentials.
