---
title: DataLoader, Profiler & Pagination
description: Eliminate N+1 queries with request-scoped DataLoaders, QueryProfilerInterceptor, and cursor pagination.
---

## Request-Scoped `BaseDataLoader[TKey, TValue]`

Decorate DataLoader subclasses with `@Injectable(scope=Scope.REQUEST)` so each HTTP request gets an isolated batching & caching instance. Concurrent `await loader.load(id)` calls in the same event-loop tick coalesce into a single `batch_load_fn(keys)` call:

```python
import asyncio
from nestapi_framework import BaseDataLoader, Injectable, Scope


@Injectable(scope=Scope.REQUEST)
class UserBatchLoader(BaseDataLoader[int, dict[str, object]]):
    async def batch_load_fn(self, keys: list[int]) -> dict[int, dict[str, object]]:
        # Single batched query (e.g., Prisma where={"id": {"in": keys}})
        return {k: {"id": k, "name": f"User-{k}"} for k in keys}


# Coalesces into a single batch_load_fn([1, 2]) call:
users = await asyncio.gather(loader.load(1), loader.load(2), loader.load(1))
```

## `QueryProfilerInterceptor` (N+1 Detector)

Attach `QueryProfilerInterceptor` via `@UseInterceptors` to track per-request query count, total DB duration (ms), and duplicate query patterns:

```python
from nestapi_framework import Controller, Get, QueryProfilerInterceptor, UseInterceptors


@Controller("/posts")
@UseInterceptors(QueryProfilerInterceptor(max_queries=20, max_duplicates=3, strict=True))
class PostsController:
    @Get("/")
    async def list_posts(self) -> list[dict[str, object]]:
        return []
```

In `strict=True` mode, exceeding `max_queries` or `max_duplicates` raises `NPlusOneDetectedException`. In non-strict mode, it logs a structured warning and sets `X-DB-Query-Count` and `X-DB-Query-Time-Ms` headers on `Response` objects.

## Cursor-Based Pagination

Use `CursorPageQuery` and `PaginatedResponse[T]` for O(1) keyset pagination:

```python
from nestapi_framework import CursorPageQuery, PaginatedResponse
```

- `CursorPageQuery`: `cursor: str | int | None = None`, `limit: int = Field(default=20, ge=1, le=100)`
- `PaginatedResponse[T]`: `items: list[T]`, `next_cursor: str | int | None = None`, `has_more: bool = False`, `total_count: int | None = None`
