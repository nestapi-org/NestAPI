from __future__ import annotations

import uuid
from collections import Counter
from contextvars import ContextVar, Token
from dataclasses import dataclass, field
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Send
from starlette.types import Scope as ASGIScope

from nestapi_framework.common.exceptions import NestAPIException


@dataclass(slots=True)
class QueryMetric:
    """Single recorded database query event."""

    query: str
    duration_ms: float
    model: str | None = None
    operation: str | None = None


@dataclass(slots=True)
class QueryMetrics:
    """Aggregated per-request database query metrics."""

    queries: list[QueryMetric] = field(default_factory=list)

    def record(
        self,
        query: str,
        duration_ms: float,
        *,
        model: str | None = None,
        operation: str | None = None,
    ) -> None:
        """Record a single query execution."""
        self.queries.append(
            QueryMetric(query=query, duration_ms=duration_ms, model=model, operation=operation)
        )

    @property
    def total_count(self) -> int:
        """Return total number of queries executed in the current request."""
        return len(self.queries)

    @property
    def total_duration_ms(self) -> float:
        """Return total DB execution time in milliseconds."""
        return sum(q.duration_ms for q in self.queries)

    def duplicate_counts(self, min_count: int = 2) -> dict[str, int]:
        """Return query patterns executed at least `min_count` times."""
        counts = Counter(q.query for q in self.queries)
        return {pattern: count for pattern, count in counts.items() if count >= min_count}


@dataclass(slots=True)
class RequestContextData:
    """Per-request state stored in `contextvars.ContextVar`."""

    request_id: str
    user: Any = None
    db_transaction: Any = None
    query_metrics: QueryMetrics = field(default_factory=QueryMetrics)


_request_context_var: ContextVar[RequestContextData | None] = ContextVar(
    "nestapi_framework_request_context", default=None
)


class RequestContext:
    """Async-safe request-scoped context backed by `contextvars.ContextVar`."""

    @staticmethod
    def init(
        request_id: str | None = None,
        *,
        user: Any = None,
    ) -> Token[RequestContextData | None]:
        """Initialize a new request context for the current async execution flow."""
        data = RequestContextData(
            request_id=request_id or uuid.uuid4().hex,
            user=user,
        )
        return _request_context_var.set(data)

    @staticmethod
    def reset(token: Token[RequestContextData | None]) -> None:
        """Restore the previous request context using the token from `init()`."""
        _request_context_var.reset(token)

    @staticmethod
    def current_or_none() -> RequestContextData | None:
        """Return the active `RequestContextData` or None if outside a request."""
        return _request_context_var.get()

    @staticmethod
    def current() -> RequestContextData:
        """Return the active `RequestContextData`, raising if uninitialized."""
        data = _request_context_var.get()
        if data is None:
            raise NestAPIException(
                "RequestContext is not active in the current async execution context."
            )
        return data

    @staticmethod
    def get_request_id() -> str | None:
        """Return the current request ID, or None if outside a request."""
        data = _request_context_var.get()
        return data.request_id if data is not None else None

    @staticmethod
    def get_user() -> Any:
        """Return the authenticated user stored on the current request context."""
        data = _request_context_var.get()
        return data.user if data is not None else None

    @staticmethod
    def set_user(user: Any) -> None:
        """Attach a user object to the current request context."""
        RequestContext.current().user = user

    @staticmethod
    def get_transaction() -> Any:
        """Return the active Prisma transaction client, if any."""
        data = _request_context_var.get()
        return data.db_transaction if data is not None else None

    @staticmethod
    def set_transaction(tx: Any) -> Any:
        """Set the active Prisma transaction client and return the previous one."""
        ctx = RequestContext.current()
        prev = ctx.db_transaction
        ctx.db_transaction = tx
        return prev

    @staticmethod
    def get_query_metrics() -> QueryMetrics | None:
        """Return per-request `QueryMetrics` if a request context is active."""
        data = _request_context_var.get()
        return data.query_metrics if data is not None else None


class RequestContextMiddleware:
    """Pure ASGI middleware that initializes and cleans up `RequestContext` per request."""

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: ASGIScope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        request_id: str | None = None
        for raw_key, raw_val in scope.get("headers", ()):
            if raw_key.lower() == b"x-request-id":
                request_id = raw_val.decode("latin-1")
                break

        resolved_id = request_id or uuid.uuid4().hex
        token = RequestContext.init(request_id=resolved_id)

        async def send_with_request_id(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                has_req_id = any(k.lower() == b"x-request-id" for k, _ in headers)
                if not has_req_id:
                    headers.append((b"x-request-id", resolved_id.encode("latin-1")))
                    message["headers"] = headers
            await send(message)

        try:
            await self._app(scope, receive, send_with_request_id)
        finally:
            RequestContext.reset(token)
