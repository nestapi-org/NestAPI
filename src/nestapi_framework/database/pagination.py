from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import Field

from nestapi_framework.typing.dto import BaseDTO

T = TypeVar("T")


class CursorPageQuery(BaseDTO):
    """Cursor-based pagination query parameters (O(1) keyset pagination)."""

    cursor: str | int | None = None
    limit: int = Field(default=20, ge=1, le=100)


class PaginatedResponse(BaseDTO, Generic[T]):
    """Generic cursor-paginated response envelope."""

    items: list[T]
    next_cursor: str | int | None = None
    has_more: bool = False
    total_count: int | None = None
