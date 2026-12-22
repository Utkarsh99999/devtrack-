# DevTrack – Phased Roadmap

> Status legend: `[ ]` Not started · `[~]` In progress · `[x]` Complete & verified

- [x] **Phase 1: Architecture, Environment & Skeleton** — Docker Compose (Postgres 16, Redis 7, FastAPI, Celery worker, Celery beat), logging, request IDs, error envelope, Postman, Angular shell
- [x] **Phase 2: Python Fundamentals Through Business Logic** — `task_domain.py`, `decorators.py`, `protocols.py`, `streaming.py` + unit tests
- [x] **Phase 3: FastAPI Core, Routing, Schemas, Dependencies & Errors** — `Annotated` dependencies, Pydantic v2 validators, `/api/v1/workflow/*` + API tests
- [x] **Phase 4: PostgreSQL, SQLAlchemy 2.x & Alembic** — 14-table relational schema, composite indexes, partial unique index, initial Alembic migration, idempotent `scripts/seed.py`
- [x] **Phase 5: Authentication & Authorization** — Argon2 (threadpool), JWT access tokens, refresh token rotation with family reuse detection, Redis password reset tokens, RBAC, User Management
- [x] **Phase 6: Organizations & Team Management** — Multi-tenant org isolation, invitations (create/accept/reject), member role management
- [x] **Phase 7: Projects & Task CRUD** — Project stats/archive/delete constraints, task state machine (`completed_at` invariant), project-member assignee rule, labels
- [x] **Phase 8: Comments, Attachments & Activity Logs** — Authorized comments, validated local file upload/download/delete, audit log trail
- [x] **Phase 9: Search, Filtering, Sorting, Pagination & Dashboard Analytics** — Offset AND cursor pagination, multi-filter queries, SQL aggregate dashboard metrics
- [x] **Phase 10: Angular Frontend Integration** — Login, Register, Forgot Password, Dashboard, Organizations & Team, Projects, Kanban Board, Task Details (comments + attachments), Notifications, Reports & CSV export, Profile, System Status + `authInterceptor` + `authGuard`/`guestGuard`
- [x] **Phase 11: Notifications, Redis & Celery** — In-app notifications, Celery email/report/beat tasks, streaming CSV export reusing Phase 2 generator
- [x] **Phase 12: Testing & Verification** — Full end-to-end PostgreSQL integration test (`tests/integration/test_full_flow.py`), unit & API tests (`37/37` passing)
- [ ] **Phase 13: AI, RAG & MCP Server (Optional Later Phase)** — Document upload, embeddings, vector DB, RAG assistant, MCP tool server (requires external LLM/vector config; intentionally not stubbed with fake code)
