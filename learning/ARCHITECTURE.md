# DevTrack – System Architecture

## 1. High-Level Architecture

```mermaid
flowchart LR
    Browser["Browser (Angular 17 Standalone SPA)"]
    API["FastAPI Backend (Python 3.12, Uvicorn)"]
    DB[("PostgreSQL 16")]
    Redis[("Redis 7 (Broker, Cache, Rate Limit)")]
    Worker["Celery Worker (Notifications, CSV Exports, Reminders)"]
    Beat["Celery Beat (Scheduled Jobs)"]
    Storage["Local File Storage (Attachments)"]
    AI["Future Phase 13: Vector DB + LLM + MCP Server"]

    Browser -->|"HTTPS + JSON / JWT Bearer"| API
    API -->|"SQLAlchemy 2.x Async (asyncpg)"| DB
    API -->|"Cache / Token Blacklist / Task Enqueue"| Redis
    API -->|"Authorized Stream I/O"| Storage
    Redis -->|"Broker Queue"| Worker
    Beat -->|"Periodic Triggers"| Redis
    Worker -->|"Sync/Scoped DB Updates"| DB
    Worker -->|"Email / Notification Dispatch"| DB
    Worker -->|"Large Report Files"| Storage
    API -.->|"Phase 13 Only"| AI
```

## 2. Backend Request Lifecycle (Layered Architecture)

Every request generally follows this explicit path:

```
Angular Component
  -> Angular Service (TaskService / AuthService / etc.)
  -> HttpClient + AuthInterceptor (attaches Bearer JWT, handles 401 refresh rotation)
  -> FastAPI RequestID & Timing Middleware
  -> CORS Middleware
  -> FastAPI Router (/api/v1/...)
  -> FastAPI Dependencies (Auth, CurrentUser, OrgScope, Permissions, AsyncSession)
  -> Pydantic v2 Request Schema Validation
  -> Service Layer (Business rules, transactions, domain checks, audit events)
  -> Repository Layer (SQLAlchemy 2.x queries, pagination, filters, joins)
  -> PostgreSQL (asyncpg connection pool)
  <- Response travels back through Repository -> Service -> Pydantic Response Schema -> JSON
```

### When to Skip the Repository Layer
Not every endpoint needs an artificial pass-through repository method:
- **Use a Repository** when a query is complex, reused across services, involves joins/aggregations/cursor pagination, or needs clean isolation for unit-testing services with fakes.
- **Query directly inside a Service** for trivial one-off operations (e.g., health `SELECT 1`, single-use admin lookup) to avoid boilerplate wrappers.

## 3. Database Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ REFRESH_TOKENS : "has"
    USERS ||--o{ ORGANIZATION_MEMBERS : "joins"
    ORGANIZATIONS ||--o{ ORGANIZATION_MEMBERS : "contains"
    ORGANIZATIONS ||--o{ INVITATIONS : "sends"
    ORGANIZATIONS ||--o{ PROJECTS : "owns"
    ORGANIZATIONS ||--o{ LABELS : "defines"
    PROJECTS ||--o{ PROJECT_MEMBERS : "includes"
    USERS ||--o{ PROJECT_MEMBERS : "assigned_to"
    PROJECTS ||--o{ TASKS : "tracks"
    USERS ||--o{ TASKS : "reports_or_assigned"
    TASKS ||--o{ TASK_COMMENTS : "has"
    USERS ||--o{ TASK_COMMENTS : "writes"
    TASKS ||--o{ TASK_ATTACHMENTS : "stores"
    USERS ||--o{ TASK_ATTACHMENTS : "uploads"
    TASKS ||--o{ TASK_LABELS : "tagged_with"
    LABELS ||--o{ TASK_LABELS : "applied_to"
    USERS ||--o{ NOTIFICATIONS : "receives"
    ORGANIZATIONS ||--o{ ACTIVITY_LOGS : "records"
    USERS ||--o{ ACTIVITY_LOGS : "performs"

    USERS {
        uuid id PK
        string email UK
        string password_hash
        string full_name
        string avatar_url
        string system_role
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    REFRESH_TOKENS {
        uuid id PK
        uuid user_id FK
        string token_hash UK
        uuid family_id
        timestamp expires_at
        timestamp revoked_at
        timestamp created_at
    }

    ORGANIZATIONS {
        uuid id PK
        string name
        string slug UK
        string description
        uuid owner_id FK
        timestamp created_at
        timestamp updated_at
    }

    ORGANIZATION_MEMBERS {
        uuid id PK
        uuid organization_id FK
        uuid user_id FK
        string role
        timestamp joined_at
    }

    INVITATIONS {
        uuid id PK
        uuid organization_id FK
        string email
        string role
        string token_hash UK
        string status
        uuid invited_by_id FK
        timestamp expires_at
        timestamp created_at
    }

    PROJECTS {
        uuid id PK
        uuid organization_id FK
        string key
        string name
        string description
        string status
        uuid created_by_id FK
        timestamp archived_at
        timestamp created_at
        timestamp updated_at
    }

    PROJECT_MEMBERS {
        uuid id PK
        uuid project_id FK
        uuid user_id FK
        string role
        timestamp added_at
    }

    TASKS {
        uuid id PK
        uuid project_id FK
        uuid organization_id FK
        integer issue_number
        string title
        text description
        string status
        string priority
        uuid assignee_id FK
        uuid reporter_id FK
        timestamp due_date
        timestamp completed_at
        timestamp created_at
        timestamp updated_at
    }

    TASK_COMMENTS {
        uuid id PK
        uuid task_id FK
        uuid author_id FK
        text body
        boolean is_edited
        timestamp created_at
        timestamp updated_at
    }

    TASK_ATTACHMENTS {
        uuid id PK
        uuid task_id FK
        uuid uploaded_by_id FK
        string original_filename
        string storage_key UK
        string content_type
        bigint size_bytes
        timestamp created_at
    }

    LABELS {
        uuid id PK
        uuid organization_id FK
        string name
        string color_hex
    }

    TASK_LABELS {
        uuid task_id PK,FK
        uuid label_id PK,FK
    }

    NOTIFICATIONS {
        uuid id PK
        uuid user_id FK
        uuid organization_id FK
        string type
        string title
        text message
        jsonb payload
        boolean is_read
        timestamp read_at
        timestamp created_at
    }

    ACTIVITY_LOGS {
        uuid id PK
        uuid organization_id FK
        uuid actor_id FK
        string entity_type
        uuid entity_id
        string action
        jsonb metadata
        timestamp created_at
    }
```

### Planned Unique Constraints & Composite Indexes
- `organization_members`: `UNIQUE (organization_id, user_id)`
- `project_members`: `UNIQUE (project_id, user_id)`
- `projects`: `UNIQUE (organization_id, key)` (e.g. `DEV`, `WEB`)
- `tasks`: `UNIQUE (project_id, issue_number)`
- `tasks`: composite indexes on `(project_id, status, priority)`, `(organization_id, assignee_id, status)`, `(created_at DESC, id DESC)` (cursor pagination)
- `labels`: `UNIQUE (organization_id, name)`
- `activity_logs`: index on `(organization_id, entity_type, entity_id, created_at DESC)`
- `notifications`: partial/composite index on `(user_id, is_read, created_at DESC)`
- `invitations`: unique partial index for pending invites per `(organization_id, email)`

## 4. Folder Structure

```text
devtrack/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app factory, lifespan, middleware, error handlers
│   │   ├── api/v1/
│   │   │   ├── router.py           # Aggregates all v1 feature routers
│   │   │   └── routers/            # HTTP boundary: route handlers only
│   │   ├── core/
│   │   │   ├── config.py           # Pydantic Settings v2 (env vars, typed validation)
│   │   │   ├── logging.py          # Structured logging + request correlation ID
│   │   │   ├── exceptions.py       # Domain exception hierarchy + HTTP mapping
│   │   │   └── security.py         # (Phase 5) Password hashing & JWT helpers
│   │   ├── db/
│   │   │   ├── base.py             # SQLAlchemy 2.0 DeclarativeBase + mixins
│   │   │   └── session.py          # Async engine, session pool, get_db dependency
│   │   ├── dependencies/           # (Phase 5+) FastAPI Depends: auth, org scope, RBAC
│   │   ├── middleware/
│   │   │   └── request_id.py       # Correlation ID + latency logging middleware
│   │   ├── models/                 # (Phase 4+) SQLAlchemy ORM table definitions
│   │   ├── schemas/                # Pydantic v2 request/response DTOs
│   │   ├── services/               # (Phase 2+) Business logic & transactions
│   │   ├── repositories/           # (Phase 4+) Reusable SQLAlchemy query classes
│   │   ├── workers/
│   │   │   └── celery_app.py       # Celery + Redis configuration (tasks added Phase 11)
│   │   └── utils/                  # (Phase 2+) Pure helper functions
│   ├── migrations/                 # Alembic async migration environment + revisions
│   ├── tests/
│   │   ├── conftest.py             # Shared async HTTPX client & fixtures
│   │   ├── unit/
│   │   ├── integration/
│   │   └── api/
│   ├── scripts/                    # Seed/dev utility scripts (Phase 4+)
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── Dockerfile
│   └── .env.example
├── frontend/                       # Angular 17 standalone SPA (feature-based)
│   └── src/app/
│       ├── core/                   # Singleton services, interceptors, guards, models
│       ├── shared/                 # Reusable UI components, pipes, directives
│       ├── layout/                 # App shell (sidebar, topbar, breadcrumbs)
│       └── features/               # Lazy-loaded feature routes (auth, dashboard, orgs, projects, tasks, etc.)
├── learning/                       # Living study docs & concept tracker
├── postman/                        # Postman collection & local environment
├── docker-compose.yml              # Postgres, Redis, FastAPI, Celery worker, Celery beat
└── README.md
```

## 5. Async vs Sync Execution Strategy
- **Async (`async def`)** in FastAPI endpoints doing **I/O-bound** work with async drivers: PostgreSQL (`asyncpg`), Redis (`redis.asyncio`), outbound HTTP (`httpx.AsyncClient`).
- **Sync (`def` or Celery worker)** for:
  - CPU-bound work (password hashing with Argon2/bcrypt should run in a threadpool via `anyio.to_thread.run_sync` or sync helper; large CSV/PDF/embeddings in Celery).
  - Celery background tasks (Celery workers are synchronous process-pool/prefork workers by default — simpler and safer than mixing event loops in Celery).
  - Alembic migrations (executed synchronously via `connection.run_sync(...)` inside async `env.py`).

## 6. Angular Page & Feature Map (16 Pages)

| # | Page | Route | Feature Module | Phase |
|---|---|---|---|---|
| 1 | Login | `/auth/login` | `auth` | Phase 10 |
| 2 | Register | `/auth/register` | `auth` | Phase 10 |
| 3 | Forgot Password | `/auth/forgot-password` | `auth` | Phase 10 |
| 4 | Main Dashboard | `/dashboard` | `dashboard` | Phase 10 |
| 5 | Organization List | `/organizations` | `organizations` | Phase 10 |
| 6 | Organization Details | `/organizations/:orgId` | `organizations` | Phase 10 |
| 7 | Team Members | `/organizations/:orgId/members` | `organizations` | Phase 10 |
| 8 | Project List | `/projects` | `projects` | Phase 10 |
| 9 | Project Details | `/projects/:projectId` | `projects` | Phase 10 |
| 10 | Kanban Task Board | `/projects/:projectId/board` | `tasks` | Phase 10 |
| 11 | Task Details | `/tasks/:taskId` | `tasks` | Phase 10 |
| 12 | Create / Edit Task | `/projects/:projectId/tasks/new` & `/tasks/:taskId/edit` | `tasks` | Phase 10 |
| 13 | User Profile | `/profile` | `users` | Phase 10 |
| 14 | Notifications | `/notifications` | `notifications` | Phase 11 |
| 15 | Reports | `/reports` | `reports` | Phase 11 |
| 16 | Settings | `/settings` | `settings` | Phase 10 |

### Core Angular Building Blocks
- **Services**: `ApiClientService`, `AuthService`, `OrganizationService`, `ProjectService`, `TaskService`, `UserService`, `NotificationService`, `ReportService`, `ToastService`, `SystemHealthService` (Phase 1 active).
- **Interceptors**: `authInterceptor` (Bearer JWT + refresh rotation), `errorInterceptor` (maps API error envelope to toast/inline error).
- **Guards**: `authGuard`, `guestGuard`, `roleGuard`.
- **Shared Components**: `StatusBadgeComponent`, `PriorityBadgeComponent`, `DataTableComponent`, `ConfirmDialogComponent`, `EmptyStateComponent`, `LoadingSpinnerComponent`, `PaginationComponent`.
- **Pipes & Directives**: `RelativeTimePipe`, `FileSizePipe`, `HasPermissionDirective`.
