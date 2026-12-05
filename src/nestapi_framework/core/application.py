from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Any

import uvicorn
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from nestapi_framework.common.enums import Scope
from nestapi_framework.common.exceptions import HttpException
from nestapi_framework.common.interfaces import (
    CanActivate,
    ExceptionFilter,
    Interceptor,
    MiddlewareConfig,
    NestMiddleware,
)
from nestapi_framework.common.lifecycle import (
    BeforeApplicationShutdown,
    OnApplicationBootstrap,
    OnApplicationShutdown,
    OnModuleDestroy,
    OnModuleInit,
)
from nestapi_framework.concurrency.context import RequestContextMiddleware
from nestapi_framework.core.container import DIContainer
from nestapi_framework.core.module_loader import ModuleLoader, ModuleRef
from nestapi_framework.core.router_adapter import RouterAdapter, _maybe_await, _resolve_component
from nestapi_framework.decorators.controller import get_controller_metadata


def _resolve_route_prefixes(routes: list[str | type[Any]]) -> list[str]:
    if not routes:
        return ["/"]
    prefixes: list[str] = []
    for route in routes:
        if isinstance(route, str):
            if route == "*":
                prefixes.append("/")
            else:
                prefixes.append("/" + route.lstrip("/") if route else "/")
        elif isinstance(route, type):
            meta = get_controller_metadata(route)
            if meta is not None:
                prefixes.append(meta.prefix or "/")
    return prefixes or ["/"]


def _path_matches(path: str, prefixes: list[str]) -> bool:
    for prefix in prefixes:
        if prefix == "/" or path == prefix or path.startswith(prefix.rstrip("/") + "/"):
            return True
    return False


class Application:
    """Wrapper around a FastAPI application managed by NestAPI's IoC container."""

    def __init__(
        self,
        fastapi_app: FastAPI,
        container: DIContainer,
        modules: list[ModuleRef],
        root_module_ref: ModuleRef,
    ) -> None:
        self._fastapi_app = fastapi_app
        self._container = container
        self._modules = modules
        self._root_module_ref = root_module_ref
        self._global_guards: list[type[CanActivate] | CanActivate] = []
        self._global_interceptors: list[type[Interceptor] | Interceptor] = []
        self._global_filters: list[type[ExceptionFilter] | ExceptionFilter] = []

    def get_fastapi_instance(self) -> FastAPI:
        """Return the underlying `FastAPI` instance as an escape hatch."""
        return self._fastapi_app

    def use_global_guards(self, *guards: type[CanActivate] | CanActivate) -> Application:
        """Register guards applied to every route in the application."""
        self._global_guards.extend(guards)
        return self

    def use_global_interceptors(
        self, *interceptors: type[Interceptor] | Interceptor
    ) -> Application:
        """Register interceptors applied to every route in the application."""
        self._global_interceptors.extend(interceptors)
        return self

    def use_global_filters(self, *filters: type[ExceptionFilter] | ExceptionFilter) -> Application:
        """Register exception filters applied to every route in the application."""
        self._global_filters.extend(filters)
        return self

    def resolve(self, token: Any, module_cls: type[Any] | None = None) -> Any:
        """Resolve a provider token from the root module (or a specified module)."""
        target_ref = self._root_module_ref
        if module_cls is not None:
            for mod in self._modules:
                if mod.module_cls is module_cls:
                    target_ref = mod
                    break
        return self._container.resolve(token, target_ref)

    def run(
        self,
        host: str = "127.0.0.1",
        port: int = 8000,
        **uvicorn_kwargs: Any,
    ) -> None:
        """Start the Uvicorn ASGI server."""
        uvicorn.run(self._fastapi_app, host=host, port=port, **uvicorn_kwargs)


class AppFactory:
    """Factory responsible for booting the NestAPI module graph and FastAPI app."""

    @staticmethod
    def create(
        root_module: type[Any],
        *,
        title: str = "NestAPI Application",
        version: str = "0.1.0",
        **fastapi_kwargs: Any,
    ) -> Application:
        """Bootstrap the DI container, load all modules, and mount controllers onto FastAPI."""
        loader = ModuleLoader()
        modules = loader.load(root_module)
        root_ref = loader.get_module_ref(root_module)
        assert root_ref is not None

        container = DIContainer()
        user_lifespan = fastapi_kwargs.pop("lifespan", None)

        @asynccontextmanager
        async def _lifespan(fapp: FastAPI) -> AsyncIterator[None]:
            lifecycle_instances: list[Any] = []
            for mod_ref in modules:
                if mod_ref.instance is not None:
                    lifecycle_instances.append(mod_ref.instance)
                for token, binding in mod_ref.own_providers.items():
                    if binding.scope == Scope.SINGLETON:
                        lifecycle_instances.append(container.resolve(token, mod_ref))

            for inst in lifecycle_instances:
                if isinstance(inst, OnModuleInit):
                    await inst.on_module_init()

            for inst in lifecycle_instances:
                if isinstance(inst, OnApplicationBootstrap):
                    await inst.on_application_bootstrap()

            try:
                if user_lifespan is not None:
                    async with user_lifespan(fapp):
                        yield
                else:
                    yield
            finally:
                for inst in reversed(lifecycle_instances):
                    if isinstance(inst, OnModuleDestroy):
                        await inst.on_module_destroy()

                for inst in reversed(lifecycle_instances):
                    if isinstance(inst, BeforeApplicationShutdown):
                        await inst.before_application_shutdown(None)

                for inst in reversed(lifecycle_instances):
                    if isinstance(inst, OnApplicationShutdown):
                        await inst.on_application_shutdown()

        fastapi_app = FastAPI(title=title, version=version, lifespan=_lifespan, **fastapi_kwargs)

        @fastapi_app.exception_handler(HttpException)
        async def _http_exception_handler(_request: Request, exc: HttpException) -> JSONResponse:
            return JSONResponse(
                status_code=exc.status_code,
                content=exc.to_dict(),
                headers=exc.headers,
            )

        app = Application(
            fastapi_app=fastapi_app,
            container=container,
            modules=modules,
            root_module_ref=root_ref,
        )

        adapter = RouterAdapter(
            container=container,
            global_guards=app._global_guards,
            global_interceptors=app._global_interceptors,
            global_filters=app._global_filters,
        )

        # Register controllers from all loaded modules
        for mod_ref in modules:
            for ctrl_cls in mod_ref.metadata.controllers:
                router = adapter.build_router(ctrl_cls, mod_ref)
                fastapi_app.include_router(router)

        # Register class-based middlewares configured on modules
        for mod_ref in modules:
            for mw_config in mod_ref.middleware_consumer.configs:
                AppFactory._register_middleware(fastapi_app, container, mod_ref, mw_config)

        # Outermost ASGI middleware: initializes & cleans up RequestContext per request
        fastapi_app.add_middleware(RequestContextMiddleware)

        return app

    @staticmethod
    def _register_middleware(
        fastapi_app: FastAPI,
        container: DIContainer,
        mod_ref: ModuleRef,
        config: MiddlewareConfig,
    ) -> None:
        prefixes = _resolve_route_prefixes(config.routes)

        for mw_spec in reversed(config.middlewares):

            async def dispatch(
                request: Request,
                call_next: Callable[[Request], Awaitable[Response]],
                spec: type[NestMiddleware] | NestMiddleware = mw_spec,
                route_prefixes: list[str] = prefixes,
            ) -> Response:
                if not _path_matches(request.url.path, route_prefixes):
                    return await call_next(request)
                mw_instance: NestMiddleware = _resolve_component(
                    spec, container, mod_ref, request_cache={}
                )
                response: Response = await _maybe_await(mw_instance.use(request, call_next))
                return response

            fastapi_app.add_middleware(BaseHTTPMiddleware, dispatch=dispatch)
