from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any, TypeVar

from nestapi_framework.common.enums import HttpMethod

F = TypeVar("F", bound=Callable[..., Any])

ROUTE_METADATA_KEY = "__nestapi_route__"


@dataclass(frozen=True, slots=True)
class RouteMetadata:
    """Metadata attached to a controller method decorated with an HTTP method decorator."""

    method: HttpMethod
    path: str = ""
    status_code: int | None = None
    response_model: Any = None
    summary: str | None = None
    description: str | None = None
    tags: tuple[str, ...] | None = None
    fastapi_kwargs: dict[str, Any] = field(default_factory=dict)


def _normalize_route_path(path: str) -> str:
    if not path or path == "/":
        return ""
    return "/" + path.lstrip("/")


def _create_route_decorator(
    http_method: HttpMethod,
    path: str = "",
    *,
    status_code: int | None = None,
    response_model: Any = None,
    summary: str | None = None,
    description: str | None = None,
    tags: Sequence[str] | None = None,
    **fastapi_kwargs: Any,
) -> Callable[[F], F]:
    def decorator(func: F) -> F:
        meta = RouteMetadata(
            method=http_method,
            path=_normalize_route_path(path),
            status_code=status_code,
            response_model=response_model,
            summary=summary,
            description=description,
            tags=tuple(tags) if tags is not None else None,
            fastapi_kwargs=dict(fastapi_kwargs),
        )
        setattr(func, ROUTE_METADATA_KEY, meta)
        return func

    return decorator


def Get(
    path: str = "",
    *,
    status_code: int | None = None,
    response_model: Any = None,
    summary: str | None = None,
    description: str | None = None,
    tags: Sequence[str] | None = None,
    **fastapi_kwargs: Any,
) -> Callable[[F], F]:
    """Register an HTTP GET route handler."""
    return _create_route_decorator(
        HttpMethod.GET,
        path,
        status_code=status_code,
        response_model=response_model,
        summary=summary,
        description=description,
        tags=tags,
        **fastapi_kwargs,
    )


def Post(
    path: str = "",
    *,
    status_code: int | None = None,
    response_model: Any = None,
    summary: str | None = None,
    description: str | None = None,
    tags: Sequence[str] | None = None,
    **fastapi_kwargs: Any,
) -> Callable[[F], F]:
    """Register an HTTP POST route handler."""
    return _create_route_decorator(
        HttpMethod.POST,
        path,
        status_code=status_code,
        response_model=response_model,
        summary=summary,
        description=description,
        tags=tags,
        **fastapi_kwargs,
    )


def Put(
    path: str = "",
    *,
    status_code: int | None = None,
    response_model: Any = None,
    summary: str | None = None,
    description: str | None = None,
    tags: Sequence[str] | None = None,
    **fastapi_kwargs: Any,
) -> Callable[[F], F]:
    """Register an HTTP PUT route handler."""
    return _create_route_decorator(
        HttpMethod.PUT,
        path,
        status_code=status_code,
        response_model=response_model,
        summary=summary,
        description=description,
        tags=tags,
        **fastapi_kwargs,
    )


def Patch(
    path: str = "",
    *,
    status_code: int | None = None,
    response_model: Any = None,
    summary: str | None = None,
    description: str | None = None,
    tags: Sequence[str] | None = None,
    **fastapi_kwargs: Any,
) -> Callable[[F], F]:
    """Register an HTTP PATCH route handler."""
    return _create_route_decorator(
        HttpMethod.PATCH,
        path,
        status_code=status_code,
        response_model=response_model,
        summary=summary,
        description=description,
        tags=tags,
        **fastapi_kwargs,
    )


def Delete(
    path: str = "",
    *,
    status_code: int | None = None,
    response_model: Any = None,
    summary: str | None = None,
    description: str | None = None,
    tags: Sequence[str] | None = None,
    **fastapi_kwargs: Any,
) -> Callable[[F], F]:
    """Register an HTTP DELETE route handler."""
    return _create_route_decorator(
        HttpMethod.DELETE,
        path,
        status_code=status_code,
        response_model=response_model,
        summary=summary,
        description=description,
        tags=tags,
        **fastapi_kwargs,
    )


def get_route_metadata(func: Callable[..., Any]) -> RouteMetadata | None:
    """Retrieve `@Get`/`@Post`/etc. metadata from a method, or None if not a route."""
    meta: RouteMetadata | None = getattr(func, ROUTE_METADATA_KEY, None)
    return meta
