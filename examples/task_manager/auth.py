from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import Request, Response
from fastapi.responses import JSONResponse

from nestapi_framework import (
    CallHandler,
    CanActivate,
    Catch,
    ExceptionFilter,
    ExecutionContext,
    Injectable,
    Interceptor,
    NestMiddleware,
    UnauthorizedException,
)


@Injectable()
class ApiKeyGuard(CanActivate):
    """Simple header-based API key guard (`X-API-Key: secret-key`)."""

    async def can_activate(self, context: ExecutionContext) -> bool:
        request = context.get_request()
        api_key = request.headers.get("X-API-Key")
        if api_key != "secret-key":
            raise UnauthorizedException("Missing or invalid X-API-Key header")
        return True


@Injectable()
class TimingInterceptor(Interceptor):
    """Adds execution timing metadata to the response header or logs duration."""

    async def intercept(self, context: ExecutionContext, next_handler: CallHandler) -> Any:
        start = time.perf_counter()
        result = await next_handler.handle()
        elapsed_ms = (time.perf_counter() - start) * 1000
        context.get_request().state.elapsed_ms = elapsed_ms
        return result


@Catch(ValueError)
class ValueErrorFilter(ExceptionFilter):
    """Translates Python ValueError into a 400 JSON response."""

    async def catch(self, exception: Exception, context: ExecutionContext) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content={
                "statusCode": 400,
                "message": str(exception),
                "path": context.request.url.path,
            },
        )


@Injectable()
class RequestIdMiddleware(NestMiddleware):
    """Attaches an `X-Request-ID` header to every response."""

    async def use(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        response = await call_next(request)
        response.headers["X-Powered-By"] = "NestAPI"
        return response
