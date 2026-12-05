from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from typing import Generic, TypeVar

TKey = TypeVar("TKey")
TValue = TypeVar("TValue")


class BaseDataLoader(ABC, Generic[TKey, TValue]):
    """Request-scoped async DataLoader that coalesces single-tick loads into a batch query.

    Subclasses should be decorated with `@Injectable(scope=Scope.REQUEST)` so each HTTP
    request receives an isolated batching and caching instance.
    """

    def __init__(self) -> None:
        self._cache: dict[TKey, TValue | None] = {}
        self._pending: dict[TKey, asyncio.Future[TValue | None]] = {}
        self._batch_scheduled = False

    @abstractmethod
    async def batch_load_fn(
        self, keys: list[TKey]
    ) -> Sequence[TValue | None] | Mapping[TKey, TValue | None]:
        """Load values for a batch of keys.

        May return either a sequence aligned with `keys` or a mapping from key to value.
        """

    async def load(self, key: TKey) -> TValue | None:
        """Load a single key, coalescing concurrent calls within the same event-loop tick."""
        if key in self._cache:
            return self._cache[key]

        if key in self._pending:
            return await self._pending[key]

        loop = asyncio.get_running_loop()
        future: asyncio.Future[TValue | None] = loop.create_future()
        self._pending[key] = future

        if not self._batch_scheduled:
            self._batch_scheduled = True
            loop.call_soon(lambda: loop.create_task(self._dispatch_batch()))

        return await future

    async def load_many(self, keys: Sequence[TKey]) -> list[TValue | None]:
        """Load multiple keys concurrently in a single batch."""
        return list(await asyncio.gather(*(self.load(k) for k in keys)))

    def prime(self, key: TKey, value: TValue | None) -> None:
        """Pre-populate the per-request cache for `key`."""
        self._cache[key] = value

    def clear(self, key: TKey) -> None:
        """Evict `key` from the per-request cache."""
        self._cache.pop(key, None)

    def clear_all(self) -> None:
        """Clear the entire per-request cache."""
        self._cache.clear()

    async def _dispatch_batch(self) -> None:
        self._batch_scheduled = False
        batch = self._pending
        self._pending = {}
        if not batch:
            return

        keys = list(batch.keys())
        try:
            raw_results = await self.batch_load_fn(keys)
            if isinstance(raw_results, Mapping):
                resolved = [raw_results.get(k) for k in keys]
            else:
                if len(raw_results) != len(keys):
                    raise ValueError(
                        f"{type(self).__name__}.batch_load_fn returned {len(raw_results)} "
                        f"items for {len(keys)} keys."
                    )
                resolved = list(raw_results)

            for key, value in zip(keys, resolved, strict=True):
                self._cache[key] = value
                fut = batch[key]
                if not fut.done():
                    fut.set_result(value)
        except Exception as exc:
            for fut in batch.values():
                if not fut.done():
                    fut.set_exception(exc)
