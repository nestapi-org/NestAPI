from __future__ import annotations

import time
from abc import ABC
from typing import Any, Generic, TypeVar

from pydantic import BaseModel

from nestapi_framework.database.prisma.service import PrismaService

TModel = TypeVar("TModel")
TCreateDTO = TypeVar("TCreateDTO", bound=BaseModel)
TUpdateDTO = TypeVar("TUpdateDTO", bound=BaseModel)


def _to_prisma_data(
    dto: BaseModel | dict[str, Any], *, exclude_none: bool = False
) -> dict[str, Any]:
    if isinstance(dto, BaseModel):
        return dto.model_dump(exclude_none=exclude_none)
    return dict(dto)


class BaseRepository(ABC, Generic[TModel, TCreateDTO, TUpdateDTO]):
    """Generic OOP repository wrapping a Prisma model delegate."""

    def __init__(self, prisma: PrismaService, model_name: str) -> None:
        self._prisma = prisma
        self._model_name = model_name

    @property
    def _delegate(self) -> Any:
        return getattr(self._prisma.active_client, self._model_name)

    async def _timed(self, operation: str, coro: Any) -> Any:
        start = time.perf_counter()
        result = await coro
        elapsed_ms = (time.perf_counter() - start) * 1000
        self._prisma.record_query(
            f"{self._model_name}.{operation}",
            elapsed_ms,
            model=self._model_name,
            operation=operation,
        )
        return result

    async def find_by_id(
        self,
        id_value: Any,
        *,
        id_field: str = "id",
        include: dict[str, Any] | None = None,
        select: dict[str, Any] | None = None,
    ) -> TModel | None:
        """Find a single record by its unique identifier."""
        kwargs: dict[str, Any] = {"where": {id_field: id_value}}
        if include is not None:
            kwargs["include"] = include
        if select is not None:
            kwargs["select"] = select
        result: TModel | None = await self._timed(
            "find_unique", self._delegate.find_unique(**kwargs)
        )
        return result

    async def find_many(
        self,
        *,
        where: dict[str, Any] | None = None,
        order: dict[str, Any] | list[dict[str, Any]] | None = None,
        take: int | None = None,
        skip: int | None = None,
        cursor: dict[str, Any] | None = None,
        include: dict[str, Any] | None = None,
        select: dict[str, Any] | None = None,
    ) -> list[TModel]:
        """Find multiple records matching optional filter, ordering, and cursor options."""
        kwargs: dict[str, Any] = {}
        if where is not None:
            kwargs["where"] = where
        if order is not None:
            kwargs["order"] = order
        if take is not None:
            kwargs["take"] = take
        if skip is not None:
            kwargs["skip"] = skip
        if cursor is not None:
            kwargs["cursor"] = cursor
        if include is not None:
            kwargs["include"] = include
        if select is not None:
            kwargs["select"] = select
        result: list[TModel] = await self._timed("find_many", self._delegate.find_many(**kwargs))
        return result

    async def create(
        self,
        data: TCreateDTO | dict[str, Any],
        *,
        include: dict[str, Any] | None = None,
    ) -> TModel:
        """Create a new record."""
        kwargs: dict[str, Any] = {"data": _to_prisma_data(data)}
        if include is not None:
            kwargs["include"] = include
        result: TModel = await self._timed("create", self._delegate.create(**kwargs))
        return result

    async def update(
        self,
        id_value: Any,
        data: TUpdateDTO | dict[str, Any],
        *,
        id_field: str = "id",
        include: dict[str, Any] | None = None,
    ) -> TModel:
        """Update an existing record by its unique identifier."""
        kwargs: dict[str, Any] = {
            "where": {id_field: id_value},
            "data": _to_prisma_data(data, exclude_none=True),
        }
        if include is not None:
            kwargs["include"] = include
        result: TModel = await self._timed("update", self._delegate.update(**kwargs))
        return result

    async def delete(
        self,
        id_value: Any,
        *,
        id_field: str = "id",
    ) -> TModel:
        """Delete a record by its unique identifier."""
        result: TModel = await self._timed(
            "delete", self._delegate.delete(where={id_field: id_value})
        )
        return result

    async def exists(self, where: dict[str, Any]) -> bool:
        """Return True if at least one record matches `where`."""
        count_val: int = await self._timed("count", self._delegate.count(where=where))
        return count_val > 0
