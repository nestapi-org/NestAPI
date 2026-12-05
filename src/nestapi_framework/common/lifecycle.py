from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class OnModuleInit(Protocol):
    """Lifecycle hook called once a module's dependencies have been resolved."""

    async def on_module_init(self) -> None: ...


@runtime_checkable
class OnApplicationBootstrap(Protocol):
    """Lifecycle hook called once all modules are initialized, before accepting traffic."""

    async def on_application_bootstrap(self) -> None: ...


@runtime_checkable
class OnModuleDestroy(Protocol):
    """Lifecycle hook called when a module is being torn down."""

    async def on_module_destroy(self) -> None: ...


@runtime_checkable
class BeforeApplicationShutdown(Protocol):
    """Lifecycle hook called before the application shuts down."""

    async def before_application_shutdown(self, signal: str | None = None) -> None: ...


@runtime_checkable
class OnApplicationShutdown(Protocol):
    """Lifecycle hook called during final application shutdown."""

    async def on_application_shutdown(self) -> None: ...
