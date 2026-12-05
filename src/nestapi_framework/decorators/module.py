from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any, TypeVar

from nestapi_framework.common.interfaces import Provider

T = TypeVar("T", bound=type[Any])

MODULE_METADATA_KEY = "__nestapi_module__"


@dataclass(frozen=True, slots=True)
class ModuleMetadata:
    """Metadata attached to a class decorated with `@Module`."""

    imports: tuple[type[Any], ...] = field(default_factory=tuple)
    controllers: tuple[type[Any], ...] = field(default_factory=tuple)
    providers: tuple[Provider, ...] = field(default_factory=tuple)
    exports: tuple[Any, ...] = field(default_factory=tuple)


def Module(
    *,
    imports: Sequence[type[Any]] = (),
    controllers: Sequence[type[Any]] = (),
    providers: Sequence[Provider] = (),
    exports: Sequence[Any] = (),
) -> Callable[[T], T]:
    """Declare a NestAPI module with its imports, controllers, providers, and exports."""

    def decorator(cls: T) -> T:
        metadata = ModuleMetadata(
            imports=tuple(imports),
            controllers=tuple(controllers),
            providers=tuple(providers),
            exports=tuple(exports),
        )
        setattr(cls, MODULE_METADATA_KEY, metadata)
        return cls

    return decorator


def get_module_metadata(cls: type[Any]) -> ModuleMetadata | None:
    """Retrieve `@Module` metadata from a class, or None if not decorated."""
    meta: ModuleMetadata | None = getattr(cls, MODULE_METADATA_KEY, None)
    return meta
