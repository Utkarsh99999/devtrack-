from __future__ import annotations

import functools
import inspect
import logging
import time
from collections.abc import Callable
from typing import Any

from app.core.exceptions import ForbiddenError
from app.services.task_domain import ActorContext, OrgRole

logger = logging.getLogger("devtrack.decorators")


def log_execution[**P, R](func: Callable[P, R]) -> Callable[P, R]:
    """Decorator that measures and logs execution time for sync OR async callables.

    Demonstrates closures, `@functools.wraps` (preserves `__name__`/`__doc__`/type hints),
    and `ParamSpec` for preserving exact function signatures.
    """
    if inspect.iscoroutinefunction(func):

        @functools.wraps(func)
        async def async_wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
            start = time.perf_counter()
            try:
                return await func(*args, **kwargs)
            finally:
                elapsed_ms = (time.perf_counter() - start) * 1000
                logger.info("%s completed in %.2fms", func.__qualname__, elapsed_ms)

        return async_wrapper  # type: ignore[return-value]

    @functools.wraps(func)
    def sync_wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.info("%s completed in %.2fms", func.__qualname__, elapsed_ms)

    return sync_wrapper


def require_roles[**P, R](*allowed_roles: OrgRole) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Parameterized decorator factory checking `actor: ActorContext` role permission.

    The inner `decorator` and `wrapper` functions form a closure over `allowed_set`.
    """
    allowed_set = frozenset(allowed_roles)

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            actor = kwargs.get("actor")
            if actor is None:
                actor = next((arg for arg in args if isinstance(arg, ActorContext)), None)

            if not isinstance(actor, ActorContext):
                raise ForbiddenError(
                    "Actor context is required for this operation.",
                    error_code="MISSING_ACTOR_CONTEXT",
                )

            if actor.role not in allowed_set:
                raise ForbiddenError(
                    f"Role '{actor.role.value}' is not authorized to perform this action.",
                    error_code="INSUFFICIENT_ROLE",
                    details={"required": sorted(r.value for r in allowed_set)},
                )

            return func(*args, **kwargs)

        return wrapper

    return decorator
