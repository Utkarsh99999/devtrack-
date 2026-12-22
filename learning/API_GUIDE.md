# DevTrack – API Guide & Endpoint Inventory

Base URL (local): `http://localhost:8000`
OpenAPI Docs: `http://localhost:8000/docs` (Swagger UI) · `http://localhost:8000/redoc`

## Standard Error Envelope

```json
{
  "success": false,
  "error": {
    "code": "NOT_FOUND",
    "message": "Resource not found.",
    "details": null,
    "request_id": "req_01J..."
  }
}
```

## Phase 1 – Active Endpoints

| Method | URL | Auth | Purpose | Code File |
|---|---|---|---|---|
| `GET` | `/health` | Public | Liveness probe (process alive) | `backend/app/api/v1/routers/health.py` |
| `GET` | `/health/ready` | Public | Readiness probe (PostgreSQL `SELECT 1` + Redis `PING`) | `backend/app/api/v1/routers/health.py` |
| `GET` | `/api/v1/info` | Public | Service metadata, version & environment info | `backend/app/api/v1/routers/health.py` |

### Example `curl` Commands
```bash
curl -i http://localhost:8000/health
curl -i http://localhost:8000/health/ready
curl -i http://localhost:8000/api/v1/info
```

## Planned API Modules (Phases 5–13)

| Module | Base Prefix | Planned Endpoints | Phase |
|---|---|---|---|
| **Auth** | `/api/v1/auth` | `register`, `login`, `logout`, `refresh`, `forgot-password`, `reset-password`, `me` | Phase 5 |
| **Users** | `/api/v1/users` | list/search/filter, create (admin), get, update profile, change password, deactivate, assign role | Phase 5 |
| **Organizations** | `/api/v1/organizations` | CRUD, list members, invite member, accept/reject invite, update role, remove member | Phase 6 |
| **Projects** | `/api/v1/organizations/{org_id}/projects` | CRUD, archive, members add/remove, settings, stats | Phase 7 |
| **Tasks** | `/api/v1/projects/{project_id}/tasks` & `/api/v1/tasks/{task_id}` | CRUD, status, priority, assignee, due date, labels, search/filter/sort, offset & cursor pagination | Phase 7 & 9 |
| **Comments** | `/api/v1/tasks/{task_id}/comments` | create, list, update, delete | Phase 8 |
| **Attachments** | `/api/v1/tasks/{task_id}/attachments` | upload, list, download (authorized), delete | Phase 8 |
| **Activity Logs** | `/api/v1/organizations/{org_id}/activity` | list/filter audit trail | Phase 8 |
| **Dashboard** | `/api/v1/organizations/{org_id}/dashboard` | summary counts, by status, by priority, productivity, recent activity | Phase 9 |
| **Notifications** | `/api/v1/notifications` | list, unread count, mark read, mark all read | Phase 11 |
| **Reports** | `/api/v1/reports` | project report, task report, CSV export (sync/async job status + download) | Phase 11 |
| **AI / RAG** | `/api/v1/ai` | document upload, semantic search, RAG assistant, MCP tool endpoint | Phase 13 |

## Phase 3 – Active Endpoints (Workflow Rules)

| Method | URL | Auth | Purpose | Code File |
|---|---|---|---|---|
| `POST` | `/api/v1/workflow/tasks/validate-transition` | Public (Phase 3 sandbox) | Validates task status transition, assignee membership, role & Pydantic v2 rules | `backend/app/api/v1/routers/workflow.py` |
| `POST` | `/api/v1/workflow/tasks/sort-by-priority?page=1&page_size=20` | Public (Phase 3 sandbox) | Sorts tasks by priority with reusable `PaginationDep` | `backend/app/api/v1/routers/workflow.py` |
