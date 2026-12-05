from __future__ import annotations

import functools
from collections.abc import Awaitable, Callable
from typing import Any, ParamSpec, TypeVar

from nestapi_framework.common.exceptions import NestAPIException
from nestapi_framework.concurrency.context import RequestContext
from nestapi_framework.database.prisma.service import PrismaService

P = ParamSpec("P")
R = TypeVar("R")


def _find_prisma_service(instance: Any, attr_name: str | None) -> PrismaService:
    if attr_name is not None:
        svc = getattr(instance, attr_name, None)
        if isinstance(svc, PrismaService):
            return svc
        raise NestAPIException(
            f"Attribute '{attr_name}' on {type(instance).__name__} is not a PrismaService."
        )

    for attr_val in vars(instance).values():
        if isinstance(attr_val, PrismaService):
            return attr_val

    raise NestAPIException(
        f"@Transactional() on {type(instance).__name__} requires a PrismaService attribute."
    )


def Transactional(
    *, prisma_attr: str | None = None
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
    """Execute an async service method inside a Prisma interactive transaction.

    Propagates the transaction client via `RequestContext` across nested repository/service calls.
    Reuses an existing transaction if one is already active in the current `RequestContext`.
    """

    def decorator(func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        @functools.wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            if not args:
                raise NestAPIException("@Transactional() must decorate a bound instance method.")

            instance = args[0]
            prisma_service = _find_prisma_service(instance, prisma_attr)

            # Re-entrant: if already inside a transaction, participate in it
            if RequestContext.get_transaction() is not None:
                return await func(*args, **kwargs)

            ctx_token = None
            if RequestContext.current_or_none() is None:
                ctx_token = RequestContext.init()

            try:
                async with prisma_service.client.tx() as tx:
                    prev_tx = RequestContext.set_transaction(tx)
                    try:
                        return await func(*args, **kwargs)
                    finally:
                        RequestContext.set_transaction(prev_tx)
            finally:
                if ctx_token is not None:
                    RequestContext.reset(ctx_token)

        return wrapper

    return decorator
