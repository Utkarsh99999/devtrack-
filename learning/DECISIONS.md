# Architectural Decision Records (ADRs)

## ADR-001: Project Location (`devtrack/` subfolder)
- **Context**: The active workspace (`MyProtfolio`) contains an existing React portfolio Git repository.
- **Decision**: Scaffold DevTrack inside `devtrack/` so zero existing portfolio files are modified or overwritten.
- **Consequence**: DevTrack is self-contained and can be moved to its own Git repository at any time.

## ADR-002: Docker Compose for Python Runtime
- **Context**: Local Windows environment has Node 20.10, Angular CLI 17.0.7, and Docker 25.0.2, but no local Python installation on PATH.
- **Decision**: Run FastAPI, PostgreSQL 16, Redis 7, Celery worker, and Celery beat via Docker Compose (`python:3.12-slim`), while Angular runs locally with Node 20 / Angular CLI 17.
- **Consequence**: Reproducible environment matching Linux production containers; avoids Windows compilation issues with `asyncpg`/`argon2`.

## ADR-003: PostgreSQL + SQLAlchemy 2.x Async (`asyncpg`)
- **Context**: DevTrack requires strong relational integrity, multi-tenant isolation, composite indexes, and realistic production SQL behavior.
- **Decision**: Use PostgreSQL 16 from Day 1 (never SQLite as primary DB) with SQLAlchemy 2.0 typed `Mapped` style and `asyncpg` async driver.
- **Consequence**: Endpoints remain non-blocking under DB I/O; Alembic runs migrations via `connection.run_sync(...)`.

## ADR-004: Consistent JSON Response Envelope
- **Context**: Frontend and API consumers benefit from predictable success and error shapes across all endpoints.
- **Decision**: Wrap standard responses in `ApiResponse[T]` (`success`, `data`, `meta`) and errors in `ErrorResponse` (`success: false`, `error: { code, message, details, request_id }`). Health probes return standard concise status JSON plus `request_id`.
- **Consequence**: Angular `errorInterceptor` and Pytest assertions share one uniform error contract.

## ADR-005: Angular 17 Standalone Components
- **Context**: Globally installed `@angular/cli` is `17.0.7`, compatible with Node `v20.10.0`.
- **Decision**: Use Angular 17 standalone components, functional interceptors (`HttpInterceptorFn`), functional guards (`CanActivateFn`), lazy-loaded feature routes, and SCSS.
- **Consequence**: Zero legacy `NgModule` boilerplate; aligns closely with modern Angular best practices.
