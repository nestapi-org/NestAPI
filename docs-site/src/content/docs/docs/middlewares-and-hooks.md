---
title: Middlewares & App Lifecycle Hooks
description: Class-based HTTP middlewares and async application lifespan protocols.
---

## Class-Based Middlewares (`NestMiddleware`)

Modules can implement `configure(consumer: MiddlewareConsumer)` (or inherit `NestModule`) to bind `NestMiddleware` classes to specific routes or controllers:

```python
from collections.abc import Awaitable, Callable
from fastapi import Request, Response
from nestapi_framework import Injectable, MiddlewareConsumer, Module, NestMiddleware, NestModule


@Injectable()
class RequestIdMiddleware(NestMiddleware):
    async def use(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        response = await call_next(request)
        response.headers["X-Powered-By"] = "NestAPI"
        return response


@Module(providers=[RequestIdMiddleware])
class AppModule(NestModule):
    def configure(self, consumer: MiddlewareConsumer) -> None:
        consumer.apply(RequestIdMiddleware).for_routes("*")
```

You can pass path strings (`"/tasks"`), `"*"`, or `@Controller` classes (`TasksController`) to `.for_routes(...)`.

## Async Application Lifecycle Hooks

`AppFactory.create()` wires FastAPI's `lifespan` context manager to invoke formal lifecycle `Protocol`s in topological module order on startup and reverse order on shutdown:

1. `OnModuleInit` — `async def on_module_init(self) -> None`
2. `OnApplicationBootstrap` — `async def on_application_bootstrap(self) -> None`
3. `OnModuleDestroy` — `async def on_module_destroy(self) -> None`
4. `BeforeApplicationShutdown` — `async def before_application_shutdown(self, signal: str | None = None) -> None`
5. `OnApplicationShutdown` — `async def on_application_shutdown(self) -> None`
