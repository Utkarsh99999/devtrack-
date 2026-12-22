# DevTrack – Project & Issue Management Platform

Full-stack learning & production-style application built with **Angular 17**, **FastAPI (Python 3.12)**, **SQLAlchemy 2.x (async)**, **PostgreSQL 16**, **Redis 7**, and **Celery**.

> Note: DevTrack lives cleanly inside `devtrack/` so the parent `MyProtfolio` React portfolio remains untouched. You can move `devtrack/` to its own repository at any time.

## Documentation & Learning Guides
- [ARCHITECTURE.md](learning/ARCHITECTURE.md) — System architecture, ER diagram, folder layout, request lifecycle
- [ROADMAP.md](learning/ROADMAP.md) — Phased implementation plan (Phases 1–13)
- [PYTHON_CONCEPT_TRACKER.md](learning/PYTHON_CONCEPT_TRACKER.md) — Every Python concept mapped to real code
- [JS_VS_PYTHON.md](learning/JS_VS_PYTHON.md) — Side-by-side JS/TS vs Python comparisons
- [API_GUIDE.md](learning/API_GUIDE.md) — Endpoint inventory & `curl` examples
- [DECISIONS.md](learning/DECISIONS.md) — Architectural Decision Records
- [INTERVIEW_QUESTIONS.md](learning/INTERVIEW_QUESTIONS.md) — Python backend interview questions
- [LEARNING_LOG.md](learning/LEARNING_LOG.md) — Session-by-session log & exercises

## Quick Start

### 1. Create `backend/.env`
Copy the template and replace placeholder values (do not commit `.env`):
```powershell
Copy-Item backend\.env.example backend\.env
```

### 2. Start Backend Services with Docker Compose
```powershell
docker compose up --build -d
```

Verify:
- Liveness: http://localhost:8000/health
- Readiness (DB + Redis): http://localhost:8000/health/ready
- API Info: http://localhost:8000/api/v1/info
- Swagger UI: http://localhost:8000/docs

### 3. Run Backend Tests & Linter (inside container)
```powershell
docker compose exec api pytest -v
docker compose exec api ruff check app tests
```

### 4. Run Angular Frontend Locally
```powershell
cd frontend
npm install
npm start
```
Open http://localhost:4200.

### 5. Stop Services
```powershell
docker compose down
```
