from __future__ import annotations

import asyncio
import functools
from collections.abc import Awaitable, Callable
from typing import ParamSpec, TypeVar

import anyio.to_thread

from nestapi_framework.common.exceptions import GatewayTimeoutException

P = ParamSpec("P")
R = TypeVar("R")


def Timeout(seconds: float) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
    """Enforce a strict async execution deadline, raising `GatewayTimeoutException` on expiry."""

    def decorator(func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        @functools.wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            try:
                async with asyncio.timeout(seconds):
                    return await func(*args, **kwargs)
            except TimeoutError as exc:
                raise GatewayTimeoutException(
                    f"Operation '{func.__name__}' timed out after {seconds}s"
                ) from exc

        return wrapper

    return decorator


def Retry(
    max_attempts: int = 3,
    backoff: float = 0.1,
    exceptions: tuple[type[Exception], ...] = (Exception,),
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
    """Retry an async function with exponential backoff on transient exceptions."""

    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")

    def decorator(func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        @functools.wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            last_exc: Exception | None = None
            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except exceptions as exc:
                    last_exc = exc
                    if attempt + 1 >= max_attempts:
                        raise
                    delay = backoff * (2**attempt)
                    if delay > 0:
                        await asyncio.sleep(delay)
            assert last_exc is not None
            raise last_exc

        return wrapper

    return decorator


def RunInThreadPool(func: Callable[P, R]) -> Callable[P, Awaitable[R]]:
    """Offload a synchronous blocking/CPU-bound function to AnyIO's worker thread pool."""

    @functools.wraps(func)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        bound = functools.partial(func, *args, **kwargs)
        return await anyio.to_thread.run_sync(bound)

    return wrapper
