from __future__ import annotations

import asyncio
import threading

import pytest
from fastapi.exceptions import ResponseValidationError
from fastapi.testclient import TestClient
from pydantic import ValidationError

from nestapi_framework import (
    ApiResponse,
    AppFactory,
    AsyncTaskRunner,
    BaseDTO,
    BeforeApplicationShutdown,
    Controller,
    GatewayTimeoutException,
    Get,
    ImmutableDTO,
    Injectable,
    Module,
    OnApplicationBootstrap,
    OnApplicationShutdown,
    OnModuleDestroy,
    OnModuleInit,
    RequestContext,
    Retry,
    RunInThreadPool,
    Timeout,
)


class UserCreateDTO(BaseDTO):
    first_name: str
    age: int


class UserReadDTO(ImmutableDTO):
    first_name: str
    age: int


def test_strict_dtos_and_camel_case_aliases() -> None:
    # Accepts camelCase JSON and strips whitespace
    dto = UserCreateDTO.model_validate({"firstName": "  Ada  ", "age": 30})
    assert dto.first_name == "Ada"
    assert dto.model_dump(by_alias=True) == {"firstName": "Ada", "age": 30}

    # Strict mode rejects int-as-str
    with pytest.raises(ValidationError):
        UserCreateDTO.model_validate({"firstName": "Ada", "age": "30"})

    # Extra fields forbidden
    with pytest.raises(ValidationError):
        UserCreateDTO.model_validate({"firstName": "Ada", "age": 30, "extra": True})

    # ImmutableDTO is frozen
    ro = UserReadDTO(first_name="Ada", age=30)
    with pytest.raises(ValidationError):
        ro.age = 31  # type: ignore[misc]


def test_typed_api_response_and_strict_output_validation() -> None:
    @Controller("/typed")
    class TypedController:
        @Get("/valid")
        async def valid(self) -> ApiResponse[UserReadDTO]:
            return ApiResponse(data=UserReadDTO(first_name="Grace", age=40))

        @Get("/invalid")
        async def invalid(self) -> ApiResponse[UserReadDTO]:
            return {"bad": "payload"}  # type: ignore[return-value]

    @Module(controllers=[TypedController])
    class TypedModule:
        pass

    app = AppFactory.create(TypedModule)
    client = TestClient(app.get_fastapi_instance())

    res = client.get("/typed/valid")
    assert res.status_code == 200
    assert res.json()["success"] is True
    assert res.json()["data"]["firstName"] == "Grace"

    with pytest.raises(ResponseValidationError):
        client.get("/typed/invalid")


def test_lifecycle_hooks_order_and_request_context_middleware() -> None:
    events: list[str] = []

    @Injectable()
    class LifecycleService(
        OnModuleInit,
        OnApplicationBootstrap,
        OnModuleDestroy,
        BeforeApplicationShutdown,
        OnApplicationShutdown,
    ):
        async def on_module_init(self) -> None:
            events.append("init")

        async def on_application_bootstrap(self) -> None:
            events.append("bootstrap")

        async def on_module_destroy(self) -> None:
            events.append("destroy")

        async def before_application_shutdown(self, signal: str | None = None) -> None:
            events.append("before_shutdown")

        async def on_application_shutdown(self) -> None:
            events.append("shutdown")

    @Controller("/ctx")
    class ContextController:
        @Get("/id")
        async def get_id(self) -> dict[str, str | None]:
            return {"request_id": RequestContext.get_request_id()}

    @Module(controllers=[ContextController], providers=[LifecycleService])
    class LifecycleModule:
        pass

    app = AppFactory.create(LifecycleModule)
    with TestClient(app.get_fastapi_instance()) as client:
        assert events == ["init", "bootstrap"]
        res = client.get("/ctx/id", headers={"X-Request-ID": "req-abc-123"})
        assert res.status_code == 200
        assert res.json() == {"request_id": "req-abc-123"}
        assert res.headers["X-Request-ID"] == "req-abc-123"

    assert events == ["init", "bootstrap", "destroy", "before_shutdown", "shutdown"]


@pytest.mark.asyncio
async def test_concurrency_utilities() -> None:
    # 1. AsyncTaskRunner.gather_all
    async def double(x: int) -> int:
        await asyncio.sleep(0.01)
        return x * 2

    results = await AsyncTaskRunner.gather_all(double(2), double(5))
    assert results == [4, 10]

    # 2. @Timeout
    @Timeout(0.02)
    async def slow_op() -> str:
        await asyncio.sleep(0.2)
        return "done"

    with pytest.raises(GatewayTimeoutException):
        await slow_op()

    # 3. @Retry
    attempts = 0

    @Retry(max_attempts=3, backoff=0.001, exceptions=(ValueError,))
    async def flaky_op() -> str:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise ValueError("transient")
        return "recovered"

    assert await flaky_op() == "recovered"
    assert attempts == 3

    # 4. @RunInThreadPool
    main_thread_id = threading.get_ident()

    @RunInThreadPool
    def blocking_work(x: int) -> tuple[int, bool]:
        return x + 1, threading.get_ident() != main_thread_id

    val, offloaded = await blocking_work(41)
    assert val == 42
    assert offloaded is True
