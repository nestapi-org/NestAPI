from __future__ import annotations

from collections.abc import Callable
from typing import Any

from nestapi_framework.common.interfaces import ValueProvider
from nestapi_framework.database.prisma.service import PrismaConfig, PrismaService
from nestapi_framework.decorators.module import Module


class PrismaModule:
    """Dynamic module providing and exporting `PrismaService`."""

    @classmethod
    def for_root(
        cls,
        datasource_url: str | None = None,
        log_queries: bool = False,
        *,
        client_factory: Callable[[], Any] | None = None,
    ) -> type[Any]:
        """Configure and return a dynamic `@Module` exporting `PrismaService`."""
        config = PrismaConfig(
            datasource_url=datasource_url,
            log_queries=log_queries,
            client_factory=client_factory,
        )

        @Module(
            providers=[
                ValueProvider(provide=PrismaConfig, use_value=config),
                PrismaService,
            ],
            exports=[PrismaService],
        )
        class _PrismaDynamicModule:
            pass

        _PrismaDynamicModule.__name__ = "PrismaDynamicModule"
        return _PrismaDynamicModule
