# Python Concept Tracker

> Rules: A concept is **not** marked as understood or independently implemented just because code was generated. Update the checkboxes yourself after reviewing and modifying each feature.

| # | Concept | Category | Feature Where Implemented | File Path(s) | JS/TS Comparison | Test Demonstrating It | Understood? | Implemented Independently? |
|---|---|---|---|---|---|---|---|---|
| 1 | Environment variables & typed config | Backend | App settings | `backend/app/core/config.py` | `dotenv` + `zod` | `tests/api/test_health.py` | [ ] | [ ] |
| 2 | Custom exception hierarchy | Fundamentals / Backend | Global API errors | `backend/app/core/exceptions.py` | `class AppError extends Error` | `tests/api/test_health.py` | [ ] | [ ] |
| 3 | Context variables (`contextvars`) | Async Python | Per-request correlation ID | `backend/app/core/logging.py`, `middleware/request_id.py` | `AsyncLocalStorage` | `tests/api/test_health.py` | [ ] | [ ] |
| 4 | Decorators, closures & `@functools.wraps` | Advanced Python | Timing & role checks | `core/config.py`, `utils/decorators.py` | TS Decorators / HOFs | `tests/unit/test_decorators_and_protocols.py` | [ ] | [ ] |
| 5 | Async generators (`yield`) & cleanup | Async Python | FastAPI lifespan & DB session dependency | `backend/app/main.py`, `db/session.py` | `async function*` + `finally` | `tests/api/test_health.py` | [ ] | [ ] |
| 6 | Generics (`Generic[T]` & PEP 695 `[T]`) | Type Hints | `ApiResponse[T]` & `iter_batches[T]` | `schemas/common.py`, `utils/streaming.py` | `interface ApiResponse<T>` | `tests/unit/test_decorators_and_protocols.py` | [ ] | [ ] |
| 7 | `list`, `tuple`, `set`, `dict`, `frozenset`, `MappingProxyType` | Fundamentals | Task rules & state transition map | `backend/app/services/task_domain.py` | Array, Set, Object/Map, `Object.freeze` | `tests/unit/test_task_domain.py` | [ ] | [ ] |
| 8 | Comprehensions (list/dict/set) & `zip` | Fundamentals | Label normalization & stats grouping | `backend/app/services/task_domain.py` | `.map()/.filter()/Object.fromEntries` | `tests/unit/test_task_domain.py` | [ ] | [ ] |
| 9 | `*args`, `**kwargs`, positional/keyword-only args | Fundamentals | Audit log builder & workflow rules | `backend/app/services/task_domain.py` | Rest `...args` & options object | `tests/unit/test_task_domain.py` | [ ] | [ ] |
| 10 | Shallow vs deep copy | Fundamentals | Snapshot diffing for audit logs | `backend/app/services/task_domain.py` | `{...obj}` vs `structuredClone` | `tests/unit/test_task_domain.py` | [ ] | [ ] |
| 11 | Dataclasses (`frozen`, `slots`, `default_factory`) & `StrEnum` | Advanced Python | Domain value objects & enums | `backend/app/services/task_domain.py` | TS `enum` / `interface` | `tests/unit/test_task_domain.py` | [ ] | [ ] |
| 12 | ABCs & `Protocol` (structural typing) | Advanced Python | Notification & Audit adapters | `backend/app/utils/protocols.py` | TS `abstract class` & `interface` | `tests/unit/test_decorators_and_protocols.py` | [ ] | [ ] |
| 13 | Generators (`yield`) & iterators | Advanced Python | Streaming CSV export & batch chunking | `backend/app/utils/streaming.py` | `function*` | `tests/unit/test_decorators_and_protocols.py` | [ ] | [ ] |
| 14 | Custom context managers (`__enter__`/`__aenter__`) | Advanced Python | Operation timers & cleanup | `backend/app/utils/protocols.py` | `using` / `try..finally` | `tests/unit/test_decorators_and_protocols.py` | [ ] | [ ] |
| 15 | `asyncio.gather` vs `create_task` | Async Python | Dashboard parallel queries & reminders | Planned Phase 9 / 11 | `Promise.all` / unawaited Promise | Planned Phase 9 | [ ] | [ ] |
| 16 | Threading, multiprocessing & GIL | Async Python | Password hashing offload & Celery workers | Planned Phase 5 / 11 | Worker Threads / child_process | Planned Phase 5 | [ ] | [ ] |
| 17 | SQLAlchemy 2.x relationships & transactions | Database | 14-table relational model | Planned Phase 4 | Prisma / TypeORM | Planned Phase 4 | [ ] | [ ] |
| 18 | Pytest fixtures, parametrization, mocking | Testing | Unit, integration & API suites | `tests/conftest.py` (started) | Jest/Vitest `beforeEach`/`test.each` | Ongoing | [ ] | [ ] |
| 19 | Celery + Redis retries & idempotency | Production | Async notifications & report jobs | Planned Phase 11 | BullMQ | Planned Phase 11 | [ ] | [ ] |
