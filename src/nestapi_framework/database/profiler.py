from __future__ import annotations

import logging
from typing import Any

from fastapi import Response

from nestapi_framework.common.exceptions import NPlusOneDetectedException
from nestapi_framework.common.interfaces import CallHandler, ExecutionContext, Interceptor
from nestapi_framework.concurrency.context import RequestContext

logger = logging.getLogger("nestapi_framework.database.profiler")


class QueryProfilerInterceptor(Interceptor):
    """Interceptor that tracks per-request DB query count, duration, and N+1 patterns."""

    def __init__(
        self,
        *,
        max_queries: int = 20,
        max_duplicates: int = 3,
        strict: bool = False,
    ) -> None:
        self._max_queries = max_queries
        self._max_duplicates = max_duplicates
        self._strict = strict

    async def intercept(self, context: ExecutionContext, next_handler: CallHandler) -> Any:
        result = await next_handler.handle()

        metrics = RequestContext.get_query_metrics()
        if metrics is None:
            return result

        total = metrics.total_count
        duration_ms = metrics.total_duration_ms
        duplicates = metrics.duplicate_counts(min_count=self._max_duplicates)

        if isinstance(result, Response):
            result.headers["X-DB-Query-Count"] = str(total)
            result.headers["X-DB-Query-Time-Ms"] = f"{duration_ms:.2f}"

        context.get_request().state.db_query_count = total
        context.get_request().state.db_query_time_ms = duration_ms

        if total > self._max_queries or duplicates:
            if self._strict:
                raise NPlusOneDetectedException(total_queries=total, duplicates=duplicates)
            logger.warning(
                "Potential N+1 / excessive DB queries on %s %s: "
                "total=%d (limit=%d), duration=%.2fms, duplicates=%s",
                context.get_request().method,
                context.get_request().url.path,
                total,
                self._max_queries,
                duration_ms,
                duplicates,
            )

        return result
