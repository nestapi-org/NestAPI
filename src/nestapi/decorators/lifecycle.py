from __future__ import annotations

from collections.abc import Callable
from typing import Any, TypeVar

from nestapi.common.interfaces import CanActivate, ExceptionFilter, Interceptor

T = TypeVar("T")

GUARDS_METADATA_KEY = "__nestapi_guards__"
INTERCEPTORS_METADATA_KEY = "__nestapi_interceptors__"
FILTERS_METADATA_KEY = "__nestapi_filters__"
CATCH_METADATA_KEY = "__nestapi_catch__"


def UseGuards(*guards: type[CanActivate] | CanActivate) -> Callable[[T], T]:
    """Attach one or more Guards to a controller class or route handler method."""

    def decorator(target: T) -> T:
        existing: tuple[type[CanActivate] | CanActivate, ...] = getattr(
            target, GUARDS_METADATA_KEY, ()
        )
        setattr(target, GUARDS_METADATA_KEY, (*existing, *guards))
        return target

    return decorator


def UseInterceptors(*interceptors: type[Interceptor] | Interceptor) -> Callable[[T], T]:
    """Attach one or more Interceptors to a controller class or route handler method."""

    def decorator(target: T) -> T:
        existing: tuple[type[Interceptor] | Interceptor, ...] = getattr(
            target, INTERCEPTORS_METADATA_KEY, ()
        )
        setattr(target, INTERCEPTORS_METADATA_KEY, (*existing, *interceptors))
        return target

    return decorator


def UseFilters(*filters: type[ExceptionFilter] | ExceptionFilter) -> Callable[[T], T]:
    """Attach one or more ExceptionFilters to a controller class or route handler method."""

    def decorator(target: T) -> T:
        existing: tuple[type[ExceptionFilter] | ExceptionFilter, ...] = getattr(
            target, FILTERS_METADATA_KEY, ()
        )
        setattr(target, FILTERS_METADATA_KEY, (*existing, *filters))
        return target

    return decorator


def Catch(*exceptions: type[Exception]) -> Callable[[type[Any]], type[Any]]:
    """Mark an `ExceptionFilter` class with the exception types it catches.

    If called with no arguments (`@Catch()`), catches all `Exception` subclasses.
    """

    def decorator(cls: type[Any]) -> type[Any]:
        caught = exceptions if exceptions else (Exception,)
        setattr(cls, CATCH_METADATA_KEY, caught)
        return cls

    return decorator


def get_guards_metadata(target: Any) -> tuple[type[CanActivate] | CanActivate, ...]:
    """Return guards attached to a controller class or method."""
    guards: tuple[type[CanActivate] | CanActivate, ...] = getattr(
        target, GUARDS_METADATA_KEY, ()
    )
    return guards


def get_interceptors_metadata(target: Any) -> tuple[type[Interceptor] | Interceptor, ...]:
    """Return interceptors attached to a controller class or method."""
    interceptors: tuple[type[Interceptor] | Interceptor, ...] = getattr(
        target, INTERCEPTORS_METADATA_KEY, ()
    )
    return interceptors


def get_filters_metadata(target: Any) -> tuple[type[ExceptionFilter] | ExceptionFilter, ...]:
    """Return exception filters attached to a controller class or method."""
    filters: tuple[type[ExceptionFilter] | ExceptionFilter, ...] = getattr(
        target, FILTERS_METADATA_KEY, ()
    )
    return filters


def get_catch_metadata(filter_cls: type[Any]) -> tuple[type[Exception], ...]:
    """Return the exception types handled by an `ExceptionFilter` class."""
    caught: tuple[type[Exception], ...] = getattr(filter_cls, CATCH_METADATA_KEY, (Exception,))
    return caught
