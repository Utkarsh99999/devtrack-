# JavaScript / TypeScript vs Python Reference

This document grows with each DevTrack phase. Concepts listed side-by-side are *analogous*, not always identical — pay close attention to the subtle differences.

## Phase 1 Comparisons

### 1. Project & Dependency Management
| JS / TS (Node) | Python | Key Difference |
|---|---|---|
| `package.json` + `package-lock.json` | `pyproject.toml` (+ optional lockfile via `uv`/`pip-tools`) | Python installs packages into a virtual environment (`.venv/`) or container, not a per-folder `node_modules/`. |
| `node_modules/` | `.venv/Lib/site-packages/` | Only one version of a package can live in a Python environment at a time. |

### 2. Missing Values: `undefined` / `null` vs `None`
- JS has both `undefined` (uninitialized/absent) and `null` (explicit empty).
- Python has **one** sentinel singleton: `None`. Use `is None` / `is not None` (identity check), never `== None`.
- Accessing a missing dict key raises `KeyError` (use `.get("key")` for safe lookup returning `None`), whereas JS returns `undefined`.

### 3. Per-Request Context: `AsyncLocalStorage` vs `contextvars`
- In Node.js/Express, `AsyncLocalStorage` propagates a correlation ID across `await` calls without passing it to every function.
- In Python/FastAPI, `contextvars.ContextVar` (used in `backend/app/core/logging.py`) does the exact same job safely across concurrent asyncio tasks.

### 4. TypeScript Types vs Python Type Hints
- TypeScript types are checked at **compile time** and **erased** at runtime.
- Python type hints (`str | None`, `Generic[T]`) are ignored by the Python interpreter at runtime by default — **except** when a library like **Pydantic v2** or **FastAPI** actively inspects them at runtime to parse, validate, and serialize HTTP requests!

### 5. Express Middleware vs FastAPI Dependencies (`Depends`)
- Express chains functions `(req, res, next)` for both cross-cutting logic (logging, CORS) and route-level guards (auth, roles).
- FastAPI separates them:
  - **Middleware** (`BaseHTTPMiddleware` or pure ASGI) wraps *every* HTTP request (request ID, timing, CORS).
  - **Dependencies** (`Depends(get_db)`) are explicit, typed, composable per-route/per-router injectors — closer to NestJS Dependency Injection + Guards + Pipes, with automatic cleanup via `yield`.

### 6. Async Generators (`yield`) vs `try / finally`
- In FastAPI, a dependency with `yield` runs setup before the endpoint, yields the resource (like an `AsyncSession`), and guarantees teardown after the response is sent — even if the endpoint raises an exception.

### 7. Module Imports
- JS/TS uses explicit file paths (`import { x } from './config'`).
- Python resolves dotted module paths (`from app.core.config import get_settings`) relative to `sys.path` / package root. Always run from `backend/` or with the package installed editable (`pip install -e .`).

### 8. Naming Conventions
| Construct | JS / TS | Python (PEP 8) |
|---|---|---|
| Variables / functions | `camelCase` | `snake_case` |
| Classes / Pydantic models | `PascalCase` | `PascalCase` |
| Constants | `UPPER_SNAKE_CASE` | `UPPER_SNAKE_CASE` |
| Private convention | `#field` / `private` | `_leading_underscore` (convention, not enforced) |

## Phase 2 Comparisons

### 9. Immutable Collections: `tuple`, `frozenset`, `MappingProxyType`
| JS / TS | Python | Key Difference |
|---|---|---|
| `Object.freeze([...])` | `tuple` / `frozenset` | Built-in language types that are **hashable** (can be dict keys or set elements). |
| `Object.freeze({...})` | `MappingProxyType({...})` | True read-only view over a dict; attempting `m["k"] = v` raises `TypeError` even in non-strict code. |

### 10. Comprehensions vs `.map()` / `.filter()`
- JS chains: `raw.map(s => s.trim().toLowerCase()).filter(Boolean)` (creates intermediate arrays).
- Python: `{s.strip().lower() for s in raw if s and s.strip()}` — single readable pass producing a deduplicated `set`.

### 11. Shallow vs Deep Copy
- JS: `{ ...obj }` (shallow) vs `structuredClone(obj)` (deep).
- Python: `obj.copy()` / `dict(obj)` (shallow) vs `copy.deepcopy(obj)` (deep). Used in `snapshot_task()` so nested `metadata` dicts never mutate historical audit snapshots.

### 12. `*args` / `**kwargs` vs Rest Parameters / Options Object
- JS has only rest parameters (`...args`) and destructured options objects (`{ reason }`).
- Python supports positional-only, regular, `*args` (tuple), **keyword-only** (after `*`), and `**kwargs` (dict) in one signature — see `build_audit_entry()` and `transition_task_status()`.

### 13. `@dataclass(frozen=True, slots=True)` vs TS `interface` / JS `class`
- TS `interface` disappears at runtime.
- `@dataclass` auto-generates `__init__`, `__repr__`, and `__eq__` at runtime; `frozen=True` prevents mutation; `slots=True` reduces memory overhead and catches typos in attribute names.
- **Classic trap:** `labels: list[str] = []` raises `ValueError` in dataclasses (and silently shares state in regular functions!). Always use `field(default_factory=list)`.

### 14. Decorators & Closures
- Both JS/TS and Python have closures (inner function capturing outer variables).
- Python's `@decorator` syntax is standard runtime sugar (`func = decorator(func)`). Always apply `@functools.wraps(func)` so `__name__`, `__doc__`, and FastAPI/OpenAPI introspection aren't lost!

### 15. `ABC` vs `Protocol` (Nominal vs Structural Typing)
- `ABC` (`NotificationChannel`) enforces **nominal inheritance** — subclasses must inherit from it and implement `@abstractmethod` or instantiation fails with `TypeError`.
- `Protocol` (`AuditWriter`) enforces **structural typing** (like TS `interface`) — any class with matching methods qualifies automatically without inheriting.

### 16. Generators (`yield`) vs JS `function*`
- Both suspend execution between yields and consume $O(1)$ memory for streaming exports (`stream_tasks_csv`, `iter_batches`).

### 17. Context Managers (`with` / `async with`) vs `try..finally`
- JS recently proposed `using` (`Symbol.dispose`). Python has had `with` (`__enter__`/`__exit__`) and `async with` (`__aenter__`/`__aexit__`) for years — guaranteeing cleanup even when exceptions occur.

## Phase 3 Comparisons

### 18. Pydantic v2 Validators vs Zod / class-validator
| JS / TS | Python (Pydantic v2) | Key Difference |
|---|---|---|
| `z.object({...}).strict()` | `model_config = ConfigDict(extra="forbid")` | Rejects unknown fields in JSON body with `422`. |
| `.transform(...)` | `@field_validator("labels")` | Runs per-field validation/transformation at runtime before the handler executes. |
| `.superRefine(...)` | `@model_validator(mode="after")` | Cross-field validation after all individual fields are parsed (e.g. `done` requires `completed_at`). |

### 19. `Annotated[T, Depends(...)]` vs NestJS Decorators
- Repeating `db: AsyncSession = Depends(get_db)` on every route gets verbose.
- Defining `DBSessionDep = Annotated[AsyncSession, Depends(get_db)]` lets any route simply declare `db: DBSessionDep` with full IDE autocomplete and static type safety.
- Dependencies compose cleanly (`get_request_context` itself accepts `SettingsDep`).
