<div align="center">

<h1>
  <img src="./nestapi.svg" alt="NestAPI Logo" width="52" height="38" align="absmiddle" />&nbsp;&nbsp;NestAPI
</h1>

[![Typing SVG](https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=600&size=16&duration=3000&pause=1000&color=E0234E&center=true&vCenter=true&width=540&lines=Enterprise+OOP+Framework+for+FastAPI;NestJS+Architecture+%2B+Python+Type+Safety;Modular+DI+%C2%B7+Prisma+ORM+%C2%B7+Zero+N%2B1)](https://github.com/shakib5560/NestAPI)

[![PyPI](https://img.shields.io/pypi/v/nestapi-framework?style=flat-square&color=F0144A&label=PyPI)](https://pypi.org/project/nestapi-framework/)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%20%7C%203.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Typed: PEP 561](https://img.shields.io/badge/typing-PEP%20561%20(py.typed)-3178C6?style=flat-square)](src/nestapi_framework/py.typed)
[![Ruff](https://img.shields.io/badge/linter-ruff-D7FF64?style=flat-square&logo=ruff&logoColor=black)](https://docs.astral.sh/ruff/)
[![License: MIT](https://img.shields.io/badge/license-MIT-black?style=flat-square)](LICENSE)

<p>
  <a href="#5-quick-start">Quick Start</a> ·
  <a href="#6-routing-examples">Routing</a> ·
  <a href="#7-middleware-documentation">Middleware</a> ·
  <a href="#8-api-reference">API Reference</a> ·
  <a href="#9-benchmarks">Benchmarks</a>
</p>

</div>

---

## 1. Framework Introduction

**NestAPI** is an enterprise-grade, **NestJS-inspired**, object-oriented Python backend framework built cleanly on top of **FastAPI**, **Pydantic v2**, and **Starlette**.

It brings a structured, modular architecture, a type-hint-driven **Inversion of Control (IoC) Dependency Injection** container, class-based controllers, AOP lifecycle hooks (Guards, Interceptors, Exception Filters, Middlewares), a **Prisma ORM** data layer, **Request-Scoped DataLoaders**, and **Structured Concurrency** to Python — while preserving 100% compatibility with FastAPI's native OpenAPI/Swagger ecosystem.

NestAPI ships with a PEP 561 [`py.typed`](src/nestapi_framework/py.typed) marker, providing full static type-checking (`mypy --strict` / `pyright`) and IDE autocomplete out of the box.

---

## 2. Why This Framework?

FastAPI excels at speed and OpenAPI generation, but large teams often end up inventing ad-hoc patterns for dependency wiring, module boundaries, cross-cutting concerns, and database transaction management. NestAPI solves this without sacrificing FastAPI's performance or ecosystem:

| Capability | Vanilla FastAPI | NestAPI |
| :--- | :--- | :--- |
| **Architecture** | Flat router files & manual wiring | Cohesive `@Module` graph with strict `exports` encapsulation |
| **Dependency Injection** | Manual `Depends(...)` on every route | Zero-boilerplate constructor DI (`@Injectable`) with `SINGLETON`, `REQUEST`, `TRANSIENT` scopes |
| **Routing** | Function-based handlers | Class-based `@Controller` with `@Get`, `@Post`, `@Put`, `@Patch`, `@Delete` |
| **AOP Lifecycle** | Scattered middleware/dependencies | Formal `CanActivate` Guards, `Interceptor`s, `@Catch` Exception Filters, `NestMiddleware` |
| **ORM & Transactions** | Manual session passing | `PrismaModule.for_root()`, `BaseRepository[T]`, `@Transactional()` via `contextvars` |
| **N+1 Prevention** | Manual batching | Built-in `Scope.REQUEST` `BaseDataLoader` + `QueryProfilerInterceptor` |
| **Type Safety** | Standard Pydantic models | Strict `BaseDTO` / `ImmutableDTO`, `ApiResponse[T]`, PEP 561 `py.typed` |

---

## 3. Key Features

- ❖ **Modular Architecture (`@Module`)** — Organize features into encapsulated modules with `imports`, `controllers`, `providers`, `exports`, module re-exporting, and automatic circular dependency detection.
- ❖ **IoC DI Container (`@Injectable`)** — Type-hint-driven constructor injection supporting `Scope.SINGLETON`, `Scope.REQUEST`, `Scope.TRANSIENT`, `ClassProvider` (ABC binding), `ValueProvider`, and `FactoryProvider`.
- ❖ **Class-Based Controllers (`@Controller`)** — Preserves exact method signatures so FastAPI parameter injection (`Path`, `Query`, `Body`, `Header`, Pydantic v2, `Request`, `Response`) and `/docs` Swagger UI work natively.
- ❖ **Request Lifecycle & AOP** — `@UseGuards` (`CanActivate`), `@UseInterceptors` (`Interceptor`), `@UseFilters` + `@Catch` (`ExceptionFilter`), and class-based `NestMiddleware`.
- ❖ **Prisma ORM & `@Transactional()`** — Lifecycle-managed `PrismaService`, generic `BaseRepository[TModel, TCreateDTO, TUpdateDTO]`, and `contextvars`-propagated interactive transactions.
- ❖ **N+1 Query Elimination** — Request-scoped `BaseDataLoader[TKey, TValue]` coalescing single-tick loads into batch queries, `QueryProfilerInterceptor`, and O(1) cursor pagination (`CursorPageQuery`, `PaginatedResponse[T]`).
- ❖ **Strict DTOs & `py.typed`** — `BaseDTO` (`strict=True`, `extra="forbid"`, automatic `camelCase` JSON aliasing), `ImmutableDTO`, `ApiResponse[T]`, and PEP 561 `py.typed` support.
- ❖ **Mature Async Runtime** — `OnModuleInit` / `OnApplicationBootstrap` / `OnModuleDestroy` / `OnApplicationShutdown` lifecycle hooks, `contextvars` `RequestContext`, `AsyncTaskRunner` (`asyncio.TaskGroup`), `@Timeout`, `@Retry`, and `@RunInThreadPool`.
- ❖ **Scaffolding CLI** — `nestapi new <project>` and `nestapi g module|controller|service <name>`.

---

## 4. Installation

```bash
# Core framework
pip install nestapi-framework

# With Prisma ORM support
pip install "nestapi-framework[prisma]"
```

**Requirements:** Python `3.11+`

---

## 5. Quick Start

```python
from nestapi_framework import AppFactory, Controller, Get, Injectable, Module


@Injectable()
class GreetingService:
    def greet(self, name: str) -> dict[str, str]:
        return {"message": f"Hello, {name}!"}


@Controller("/greetings", tags=["Greetings"])
class GreetingController:
    def __init__(self, service: GreetingService) -> None:
        self._service = service

    @Get("/{name}")
    async def say_hello(self, name: str) -> dict[str, str]:
        return self._service.greet(name)


@Module(
    controllers=[GreetingController],
    providers=[GreetingService],
)
class AppModule:
    pass


app = AppFactory.create(AppModule, title="My NestAPI Service")
fastapi_app = app.get_fastapi_instance()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
```

Open `http://127.0.0.1:8000/docs` to explore the auto-generated Swagger UI.

---

## 6. Routing Examples

NestAPI controllers support all native FastAPI parameter types (`Query`, `Header`, `Request`, `Response`, Pydantic v2 DTOs) without manual `Depends()` boilerplate:

```python
from fastapi import Header, Query, Response
from nestapi_framework import (
    ApiResponse,
    BaseDTO,
    Controller,
    Delete,
    Get,
    Patch,
    Post,
    UseGuards,
)


class CreateUserDTO(BaseDTO):
    full_name: str
    email: str


class UserOutDTO(BaseDTO):
    id: int
    full_name: str
    email: str


@Controller("/users", tags=["Users"])
class UsersController:
    def __init__(self, users_service: UsersService) -> None:
        self._users_service = users_service

    @Get("/")
    async def list_users(
        self,
        active: bool | None = Query(default=None, description="Filter active users"),
    ) -> ApiResponse[list[UserOutDTO]]:
        users = await self._users_service.find_all(active=active)
        return ApiResponse(data=users)

    @Post("/", status_code=201, summary="Create a new user")
    async def create_user(
        self,
        body: CreateUserDTO,
        x_trace_id: str | None = Header(default=None),
        response: Response | None = None,
    ) -> ApiResponse[UserOutDTO]:
        if x_trace_id and response is not None:
            response.headers["X-Trace-ID"] = x_trace_id
        user = await self._users_service.create(body)
        return ApiResponse(data=user, message="User created")

    @Patch("/{user_id}")
    async def update_user(self, user_id: int, body: CreateUserDTO) -> UserOutDTO:
        return await self._users_service.update(user_id, body)

    @Delete("/{user_id}")
    @UseGuards(AdminGuard)
    async def delete_user(self, user_id: int) -> dict[str, bool]:
        await self._users_service.delete(user_id)
        return {"deleted": True}
```

---

## 7. Middleware Documentation

Class-based middlewares implement `NestMiddleware` and are bound to specific routes or controllers inside a module's `configure(consumer)` method:

```python
from collections.abc import Awaitable, Callable
from fastapi import Request, Response
from nestapi_framework import Injectable, MiddlewareConsumer, Module, NestMiddleware, NestModule


@Injectable()
class TimingMiddleware(NestMiddleware):
    async def use(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        response = await call_next(request)
        response.headers["X-Powered-By"] = "NestAPI"
        return response


@Module(
    imports=[UsersModule],
    providers=[TimingMiddleware],
)
class AppModule(NestModule):
    def configure(self, consumer: MiddlewareConsumer) -> None:
        # Apply to specific controllers, path prefixes, or "*" for all routes
        consumer.apply(TimingMiddleware).for_routes(UsersController, "/health")
```

> **Note:** NestAPI also automatically registers [`RequestContextMiddleware`](src/nestapi_framework/concurrency/context.py) as the outermost ASGI middleware, initializing `RequestContext` (`request_id`, `user`, `db_transaction`, `query_metrics`) and propagating `X-Request-ID` on every request.

---

## 8. API Reference

### Decorators & Core
| Symbol | Description |
| :--- | :--- |
| `@Module(imports, controllers, providers, exports)` | Declares an encapsulated application module |
| `@Injectable(scope=Scope.SINGLETON \| REQUEST \| TRANSIENT)` | Marks a class for IoC DI resolution |
| `@Controller(prefix, tags)` | Marks a class as an HTTP controller |
| `@Get`, `@Post`, `@Put`, `@Patch`, `@Delete` | HTTP method route decorators |
| `@UseGuards`, `@UseInterceptors`, `@UseFilters`, `@Catch` | AOP lifecycle decorators |
| `AppFactory.create(AppModule)` | Boots the module graph, DI container, lifespan hooks & FastAPI |
| `Application` | Wrapper exposing `get_fastapi_instance()`, `use_global_*()`, `resolve()`, `run()` |

### Data Layer & Optimization (`nestapi_framework.database`)
| Symbol | Description |
| :--- | :--- |
| `PrismaModule.for_root(datasource_url, log_queries)` | Dynamic module exporting lifecycle-managed `PrismaService` |
| `BaseRepository[TModel, TCreateDTO, TUpdateDTO]` | Generic async CRUD repository with `include` / `select` |
| `@Transactional()` | Unit-of-Work transaction propagation via `RequestContext` |
| `BaseDataLoader[TKey, TValue]` | `Scope.REQUEST` batching & caching DataLoader |
| `QueryProfilerInterceptor` | Per-request query counter, timer & N+1 detector |
| `CursorPageQuery`, `PaginatedResponse[T]` | O(1) cursor-based pagination DTOs |

### Strict Typing & Concurrency (`nestapi_framework.typing`, `nestapi_framework.concurrency`)
| Symbol | Description |
| :--- | :--- |
| `BaseDTO`, `ImmutableDTO` | Strict Pydantic v2 DTOs with `camelCase` JSON aliasing |
| `ApiResponse[T]`, `ErrorResponse` | Typed generic response & error envelopes |
| `RequestContext` | `contextvars`-backed async request state |
| `AsyncTaskRunner` | Structured concurrency wrapper around `asyncio.TaskGroup` |
| `@Timeout`, `@Retry`, `@RunInThreadPool` | Async resilience & event-loop protection decorators |
| `OnModuleInit`, `OnApplicationBootstrap`, `OnModuleDestroy`, `BeforeApplicationShutdown`, `OnApplicationShutdown` | Async application lifecycle `Protocol`s |

---

## 9. Benchmarks

Measured in-process via `httpx.ASGITransport` over 2,000 sequential requests (after 50 warmup requests) on Python 3.12.3, comparing a raw `FastAPI` route against a NestAPI `@Controller` with `@Injectable` DI resolution and `RequestContextMiddleware`:

| Framework | Throughput | Avg Latency | Overhead |
| :--- | :--- | :--- | :--- |
| **Raw FastAPI** | `2,221.5 req/s` | `0.4502 ms/req` | baseline |
| **NestAPI** | `1,694.8 req/s` | `0.5900 ms/req` | `+0.14 ms/req` |

> *In real-world I/O-bound APIs (database queries, network calls), NestAPI's ~0.14 ms architectural overhead is negligible while providing full DI, request context isolation, and N+1 prevention.*

---

## 10. Contribution Guidelines

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for details on our code of conduct and pull request process.

```bash
git clone https://github.com/shakib5560/NestAPI.git
cd NestAPI
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

ruff check .
mypy src
pytest -v
```

---

## 11. License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.
