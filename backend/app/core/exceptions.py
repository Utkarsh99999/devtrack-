from typing import Any


class DevTrackError(Exception):
    """Base exception for all domain/application errors in DevTrack.

    JS/TS comparison: similar to `class AppError extends Error`.
    Centralizing status_code + error code here keeps route handlers clean.
    """

    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"

    def __init__(
        self,
        message: str = "An unexpected error occurred.",
        *,
        error_code: str | None = None,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if error_code is not None:
            self.error_code = error_code
        self.details = details


class BadRequestError(DevTrackError):
    status_code = 400
    error_code = "BAD_REQUEST"


class UnauthorizedError(DevTrackError):
    status_code = 401
    error_code = "UNAUTHORIZED"


class ForbiddenError(DevTrackError):
    status_code = 403
    error_code = "FORBIDDEN"


class NotFoundError(DevTrackError):
    status_code = 404
    error_code = "NOT_FOUND"


class ConflictError(DevTrackError):
    status_code = 409
    error_code = "CONFLICT"


class BusinessRuleError(DevTrackError):
    status_code = 422
    error_code = "BUSINESS_RULE_VIOLATION"
