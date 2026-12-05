from __future__ import annotations

from typing import Any


class NestAPIException(Exception):
    """Base exception for framework-level errors."""


class CircularDependencyException(NestAPIException):
    """Raised when a circular dependency is detected in modules or providers."""

    def __init__(self, cycle: list[str], kind: str = "dependency") -> None:
        self.cycle = cycle
        path = " -> ".join(cycle)
        super().__init__(f"Circular {kind} detected: {path}")


class ProviderNotFoundException(NestAPIException):
    """Raised when a requested provider token cannot be resolved in the module scope."""

    def __init__(self, token: Any, module_name: str | None = None) -> None:
        self.token = token
        self.module_name = module_name
        token_name = getattr(token, "__name__", repr(token))
        if module_name:
            msg = (
                f"NestAPI cannot resolve dependency '{token_name}' in module '{module_name}'. "
                f"Ensure it is registered in '{module_name}' providers "
                "or exported by an imported module."
            )
        else:
            msg = f"NestAPI cannot resolve dependency '{token_name}'."
        super().__init__(msg)


class HttpException(Exception):
    """Base HTTP exception mapped to structured JSON error responses."""

    def __init__(
        self,
        status_code: int,
        detail: Any = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.status_code = status_code
        self.detail = detail if detail is not None else self._default_detail()
        self.headers = headers
        super().__init__(str(self.detail))

    def _default_detail(self) -> str:
        return "HTTP Error"

    def to_dict(self) -> dict[str, Any]:
        """Serialize exception payload for JSON responses."""
        if isinstance(self.detail, dict):
            return {"statusCode": self.status_code, **self.detail}
        return {"statusCode": self.status_code, "message": self.detail}


class BadRequestException(HttpException):
    """400 Bad Request."""

    def __init__(self, detail: Any = "Bad Request", headers: dict[str, str] | None = None) -> None:
        super().__init__(status_code=400, detail=detail, headers=headers)


class UnauthorizedException(HttpException):
    """401 Unauthorized."""

    def __init__(self, detail: Any = "Unauthorized", headers: dict[str, str] | None = None) -> None:
        super().__init__(status_code=401, detail=detail, headers=headers)


class ForbiddenException(HttpException):
    """403 Forbidden."""

    def __init__(self, detail: Any = "Forbidden", headers: dict[str, str] | None = None) -> None:
        super().__init__(status_code=403, detail=detail, headers=headers)


class NotFoundException(HttpException):
    """404 Not Found."""

    def __init__(self, detail: Any = "Not Found", headers: dict[str, str] | None = None) -> None:
        super().__init__(status_code=404, detail=detail, headers=headers)


class ConflictException(HttpException):
    """409 Conflict."""

    def __init__(self, detail: Any = "Conflict", headers: dict[str, str] | None = None) -> None:
        super().__init__(status_code=409, detail=detail, headers=headers)


class UnprocessableEntityException(HttpException):
    """422 Unprocessable Entity."""

    def __init__(
        self, detail: Any = "Unprocessable Entity", headers: dict[str, str] | None = None
    ) -> None:
        super().__init__(status_code=422, detail=detail, headers=headers)


class InternalServerErrorException(HttpException):
    """500 Internal Server Error."""

    def __init__(
        self, detail: Any = "Internal Server Error", headers: dict[str, str] | None = None
    ) -> None:
        super().__init__(status_code=500, detail=detail, headers=headers)


class GatewayTimeoutException(HttpException):
    """504 Gateway Timeout."""

    def __init__(
        self, detail: Any = "Gateway Timeout", headers: dict[str, str] | None = None
    ) -> None:
        super().__init__(status_code=504, detail=detail, headers=headers)


class NPlusOneDetectedException(NestAPIException):
    """Raised in strict profiler mode when N+1 or excessive database queries are detected."""

    def __init__(
        self,
        total_queries: int,
        duplicates: dict[str, int],
    ) -> None:
        self.total_queries = total_queries
        self.duplicates = duplicates
        dup_summary = ", ".join(f"{k} (x{v})" for k, v in duplicates.items())
        super().__init__(
            f"N+1 / excessive query pattern detected: {total_queries} total queries; "
            f"duplicates: [{dup_summary}]"
        )
