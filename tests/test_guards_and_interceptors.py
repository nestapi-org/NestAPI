from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from nestapi_framework import (
    AppFactory,
    CallHandler,
    CanActivate,
    Catch,
    Controller,
    ExceptionFilter,
    ExecutionContext,
    Get,
    Injectable,
    Interceptor,
    MiddlewareConsumer,
    Module,
    NestMiddleware,
    NestModule,
    UseFilters,
    UseGuards,
    UseInterceptors,
)


@Injectable()
class AuthService:
    def is_valid_token(self, token: str | None) -> bool:
        return token == "Bearer valid"


@Injectable()
class AuthGuard(CanActivate):
    def __init__(self, auth_service: AuthService) -> None:
        self._auth_service = auth_service

    async def can_activate(self, context: ExecutionContext) -> bool:
        auth_header = context.get_request().headers.get("Authorization")
        return self._auth_service.is_valid_token(auth_header)


@Injectable()
class EnvelopeInterceptor(Interceptor):
    async def intercept(self, context: ExecutionContext, next_handler: CallHandler) -> Any:
        data = await next_handler.handle()
        return {"wrapped": True, "data": data}


class CustomDomainError(Exception):
    pass


@Catch(CustomDomainError)
class DomainErrorFilter(ExceptionFilter):
    async def catch(self, exception: Exception, context: ExecutionContext) -> JSONResponse:
        return JSONResponse(
            status_code=418,
            content={"error": str(exception), "handler": context.get_handler().__name__},
        )


@Injectable()
class HeaderMiddleware(NestMiddleware):
    async def use(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        response = await call_next(request)
        response.headers["X-Middleware"] = "applied"
        return response


@Controller("/protected")
@UseFilters(DomainErrorFilter)
class ProtectedController:
    @Get("/public")
    async def public_endpoint(self) -> dict[str, str]:
        return {"ok": "public"}

    @Get("/secret")
    @UseGuards(AuthGuard)
    @UseInterceptors(EnvelopeInterceptor)
    async def secret_endpoint(self) -> dict[str, Any]:
        return {"secret": "42"}

    @Get("/boom")
    async def boom_endpoint(self) -> dict[str, str]:
        raise CustomDomainError("teapot error")


@Module(
    controllers=[ProtectedController],
    providers=[AuthService, AuthGuard, EnvelopeInterceptor, HeaderMiddleware],
)
class SecurityModule(NestModule):
    def configure(self, consumer: MiddlewareConsumer) -> None:
        consumer.apply(HeaderMiddleware).for_routes(ProtectedController)


def test_guards_interceptors_filters_and_middleware() -> None:
    app = AppFactory.create(SecurityModule)
    client = TestClient(app.get_fastapi_instance())

    # Public route passes without guard and has middleware header
    pub = client.get("/protected/public")
    assert pub.status_code == 200
    assert pub.json() == {"ok": "public"}
    assert pub.headers["X-Middleware"] == "applied"

    # Guard blocks unauthorized request with 403
    denied = client.get("/protected/secret")
    assert denied.status_code == 403

    # Guard allows authorized request and Interceptor wraps response
    allowed = client.get("/protected/secret", headers={"Authorization": "Bearer valid"})
    assert allowed.status_code == 200
    assert allowed.json() == {"wrapped": True, "data": {"secret": "42"}}

    # ExceptionFilter catches CustomDomainError
    boom = client.get("/protected/boom")
    assert boom.status_code == 418
    assert boom.json() == {"error": "teapot error", "handler": "boom_endpoint"}


def test_task_manager_example_end_to_end() -> None:
    from examples.task_manager.main import fastapi_app

    client = TestClient(fastapi_app)

    # Unauthorized create
    assert client.post("/tasks/", json={"title": "Test"}).status_code == 401

    # Authorized create
    created = client.post(
        "/tasks/",
        json={"title": "Ship NestAPI", "description": "v0.1.0"},
        headers={"X-API-Key": "secret-key"},
    )
    assert created.status_code == 201
    assert created.headers["X-Powered-By"] == "NestAPI"
    task_id = created.json()["id"]

    # List & Get
    assert len(client.get("/tasks/").json()) >= 1
    assert client.get(f"/tasks/{task_id}").json()["title"] == "Ship NestAPI"

    # ValueErrorFilter on non-positive id
    assert client.get("/tasks/0").status_code == 400

    # Update & Delete
    patched = client.patch(
        f"/tasks/{task_id}",
        json={"completed": True},
        headers={"X-API-Key": "secret-key"},
    )
    assert patched.status_code == 200
    assert patched.json()["completed"] is True

    deleted = client.delete(f"/tasks/{task_id}", headers={"X-API-Key": "secret-key"})
    assert deleted.status_code == 200
    assert deleted.json() == {"deleted": True}
