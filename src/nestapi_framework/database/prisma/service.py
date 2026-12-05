from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from nestapi_framework.common.enums import Scope
from nestapi_framework.common.exceptions import NestAPIException
from nestapi_framework.common.lifecycle import OnApplicationShutdown, OnModuleInit
from nestapi_framework.concurrency.context import RequestContext
from nestapi_framework.decorators.injectable import Injectable


@dataclass(frozen=True, slots=True)
class PrismaConfig:
    """Configuration options for `PrismaModule.for_root()`."""

    datasource_url: str | None = None
    log_queries: bool = False
    client_factory: Callable[[], Any] | None = None


def _create_default_prisma_client(datasource_url: str | None) -> Any:
    try:
        from prisma import Prisma  # type: ignore[import-not-found]
    except ImportError as exc:
        raise NestAPIException(
            "prisma package is not installed. Install with `pip install nestapi-framework[prisma]` "
            "or `pip install prisma` and run `prisma generate`."
        ) from exc

    if datasource_url is not None:
        return Prisma(datasource={"url": datasource_url})
    return Prisma()


@Injectable(scope=Scope.SINGLETON)
class PrismaService(OnModuleInit, OnApplicationShutdown):
    """Lifecycle-managed Prisma ORM client service with transaction & query-metrics support."""

    def __init__(self, config: PrismaConfig | None = None) -> None:
        self._config = config or PrismaConfig()
        if self._config.client_factory is not None:
            self._client: Any = self._config.client_factory()
        else:
            self._client = _create_default_prisma_client(self._config.datasource_url)
        self._connected = False

    @property
    def client(self) -> Any:
        """Return the underlying Prisma client instance."""
        return self._client

    @property
    def active_client(self) -> Any:
        """Return the active `@Transactional()` client if present, else the root client."""
        tx = RequestContext.get_transaction()
        return tx if tx is not None else self._client

    @property
    def is_connected(self) -> bool:
        """Return whether the Prisma client is currently connected."""
        return self._connected

    async def on_module_init(self) -> None:
        """Connect to the database when the module initializes."""
        if not self._connected:
            await self._client.connect()
            self._connected = True

    async def on_application_shutdown(self) -> None:
        """Gracefully disconnect from the database during application shutdown."""
        if self._connected:
            await self._client.disconnect()
            self._connected = False

    def record_query(
        self,
        query: str,
        duration_ms: float,
        *,
        model: str | None = None,
        operation: str | None = None,
    ) -> None:
        """Record a query into the active `RequestContext` metrics if `log_queries` is enabled."""
        if not self._config.log_queries:
            return
        metrics = RequestContext.get_query_metrics()
        if metrics is not None:
            metrics.record(query, duration_ms, model=model, operation=operation)
