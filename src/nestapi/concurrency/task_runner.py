from __future__ import annotations

import asyncio
from collections.abc import Coroutine
from types import TracebackType
from typing import Any, TypeVar

T = TypeVar("T")


class AsyncTaskRunner:
    """Structured concurrency wrapper around `asyncio.TaskGroup`."""

    def __init__(self) -> None:
        self._group: asyncio.TaskGroup | None = None

    async def __aenter__(self) -> AsyncTaskRunner:
        self._group = asyncio.TaskGroup()
        await self._group.__aenter__()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        assert self._group is not None
        await self._group.__aexit__(exc_type, exc_val, exc_tb)

    def create_task(self, coro: Coroutine[Any, Any, T]) -> asyncio.Task[T]:
        """Schedule a coroutine inside the active `TaskGroup`."""
        if self._group is None:
            raise RuntimeError("AsyncTaskRunner must be used as an async context manager.")
        return self._group.create_task(coro)

    @staticmethod
    async def gather_all(*coros: Coroutine[Any, Any, T]) -> list[T]:
        """Run coroutines concurrently, cancelling siblings immediately on any failure."""
        tasks: list[asyncio.Task[T]] = []
        async with asyncio.TaskGroup() as tg:
            for coro in coros:
                tasks.append(tg.create_task(coro))
        return [task.result() for task in tasks]
