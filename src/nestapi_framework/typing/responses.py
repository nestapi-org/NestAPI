from __future__ import annotations

from typing import Any, Generic, TypeVar

from nestapi_framework.typing.dto import BaseDTO

T = TypeVar("T")


class ApiResponse(BaseDTO, Generic[T]):
    """Strongly-typed generic API success response envelope."""

    success: bool = True
    data: T
    message: str | None = None


class ErrorResponse(BaseDTO):
    """Strongly-typed API error response payload."""

    success: bool = False
    status_code: int
    message: str
    error: str | None = None
    path: str | None = None
    details: Any = None
