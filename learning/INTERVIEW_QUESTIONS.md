# Python Backend Interview Questions

Questions are added as we implement each phase. Answer in your own words before expanding your notes.

## Phase 1 – Architecture, Config, Logging & FastAPI Basics

1. **What is the difference between FastAPI Middleware and `Depends()` dependencies?** When would you choose one over the other?
2. **Why does Python need `contextvars.ContextVar` instead of a module-level global variable to store a `request_id` in an async server?**
3. **Why are Python type hints usually ignored at runtime, yet Pydantic v2 raises validation errors when types don't match?**
4. **In FastAPI, what happens to code *after* `yield` in a dependency function if the endpoint raises an unhandled exception?**
5. **Why shouldn't you use SQLite in development/tests if production uses PostgreSQL?**
6. **What is the difference between a liveness probe (`/health`) and a readiness probe (`/health/ready`) in Docker/Kubernetes?**
7. **How does `lru_cache` on `get_settings()` prevent re-parsing `.env` on every request, and how do you override it during pytest runs?**
8. **Why do we separate `schemas/` (Pydantic DTOs) from `models/` (SQLAlchemy ORM entities)?**

## Phase 2 – Core Python & OOP

9. **Why does `def add_label(label, labels=[])` cause a classic bug in Python? How do `@dataclass` fields prevent it?**
10. **What is the difference between `copy.copy()` (shallow) and `copy.deepcopy()`? Give a backend bug caused by using shallow copy.**
11. **Why should decorators almost always use `@functools.wraps(func)` — especially inside FastAPI?**
12. **When would you choose `typing.Protocol` over `abc.ABC` in a production codebase?**
13. **What does returning `True` vs `False` from `__exit__` in a custom context manager do?**
14. **Why is a generator (`yield`) preferred over returning a `list` when exporting 500,000 tasks to CSV?**
15. **What is the difference between `Enum` and `StrEnum` when serializing to JSON or storing in PostgreSQL?**

## Phase 3 – FastAPI Core & Pydantic v2

16. **What is the difference between `@field_validator` and `@model_validator(mode="after")` in Pydantic v2?**
17. **Why use `ConfigDict(extra="forbid")` on request schemas, and what security bug can it help prevent (mass assignment)?**
18. **Why does FastAPI catch `starlette.exceptions.HTTPException` rather than only `fastapi.HTTPException` when customizing 404 responses?**
19. **What are the benefits of defining `DBSessionDep = Annotated[AsyncSession, Depends(get_db)]` over `db: AsyncSession = Depends(get_db)`?**
