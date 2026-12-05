from __future__ import annotations

from abc import ABC, abstractmethod

import pytest
from fastapi.testclient import TestClient

from nestapi_framework import (
    AppFactory,
    CircularDependencyException,
    ClassProvider,
    Controller,
    FactoryProvider,
    Get,
    Injectable,
    Module,
    ProviderNotFoundException,
    Scope,
    ValueProvider,
)


class AbstractRepo(ABC):
    @abstractmethod
    def get_name(self) -> str: ...


@Injectable(scope=Scope.SINGLETON)
class InMemoryRepo(AbstractRepo):
    def get_name(self) -> str:
        return "in-memory"


@Injectable(scope=Scope.TRANSIENT)
class TransientToken:
    counter = 0

    def __init__(self) -> None:
        TransientToken.counter += 1
        self.id = TransientToken.counter


@Injectable(scope=Scope.REQUEST)
class RequestContext:
    counter = 0

    def __init__(self) -> None:
        RequestContext.counter += 1
        self.id = RequestContext.counter


@Injectable()
class ServiceA:
    def __init__(self, repo: AbstractRepo) -> None:
        self.repo = repo


@Injectable(scope=Scope.REQUEST)
class ServiceB:
    def __init__(self, svc_a: ServiceA, req_ctx: RequestContext) -> None:
        self.svc_a = svc_a
        self.req_ctx = req_ctx


@Controller("/di")
class DiTestController:
    def __init__(
        self,
        svc_b: ServiceB,
        req_ctx: RequestContext,
        t1: TransientToken,
        t2: TransientToken,
    ) -> None:
        self.svc_b = svc_b
        self.req_ctx = req_ctx
        self.t1 = t1
        self.t2 = t2

    @Get("/check")
    async def check(self) -> dict[str, object]:
        return {
            "repo": self.svc_b.svc_a.repo.get_name(),
            "same_request_ctx": self.req_ctx is self.svc_b.req_ctx,
            "request_ctx_id": self.req_ctx.id,
            "different_transient": self.t1 is not self.t2,
        }


def test_singleton_transient_and_abc_binding() -> None:
    TransientToken.counter = 0
    RequestContext.counter = 0

    @Module(
        controllers=[DiTestController],
        providers=[
            ClassProvider(provide=AbstractRepo, use_class=InMemoryRepo),
            TransientToken,
            RequestContext,
            ServiceA,
            ServiceB,
        ],
    )
    class DiModule:
        pass

    app = AppFactory.create(DiModule)

    # Singleton returns identical instance
    s1 = app.resolve(ServiceA)
    s2 = app.resolve(ServiceA)
    assert s1 is s2
    assert s1.repo.get_name() == "in-memory"

    # Transient returns new instance each time
    t1 = app.resolve(TransientToken)
    t2 = app.resolve(TransientToken)
    assert t1 is not t2

    # Request scope is shared within a single HTTP request, new across requests
    client = TestClient(app.get_fastapi_instance())
    r1 = client.get("/di/check").json()
    r2 = client.get("/di/check").json()

    assert r1["repo"] == "in-memory"
    assert r1["same_request_ctx"] is True
    assert r1["different_transient"] is True
    assert r2["same_request_ctx"] is True
    assert r1["request_ctx_id"] != r2["request_ctx_id"]


def test_value_and_factory_providers() -> None:
    class ConfigDict(dict):  # type: ignore[type-arg]
        pass

    class DbClient:
        def __init__(self, dsn: str) -> None:
            self.dsn = dsn

    @Module(
        providers=[
            ValueProvider(provide=ConfigDict, use_value=ConfigDict(dsn="sqlite:///:memory:")),
            FactoryProvider(
                provide=DbClient,
                use_factory=lambda cfg: DbClient(cfg["dsn"]),
                inject=[ConfigDict],
            ),
        ]
    )
    class ConfigModule:
        pass

    app = AppFactory.create(ConfigModule)
    db = app.resolve(DbClient)
    assert db.dsn == "sqlite:///:memory:"


def test_circular_provider_dependency_raises() -> None:
    @Injectable()
    class CycleA:
        def __init__(self, b: CycleB) -> None:
            self.b = b

    @Injectable()
    class CycleB:
        def __init__(self, a: CycleA) -> None:
            self.a = a

    # Update annotations to actual classes
    CycleA.__init__.__annotations__["b"] = CycleB
    CycleB.__init__.__annotations__["a"] = CycleA

    @Module(providers=[CycleA, CycleB])
    class CycleModule:
        pass

    app = AppFactory.create(CycleModule)
    with pytest.raises(CircularDependencyException):
        app.resolve(CycleA)


def test_missing_provider_raises() -> None:
    @Injectable()
    class UnregisteredDep:
        pass

    @Injectable()
    class ConsumerService:
        def __init__(self, dep: UnregisteredDep) -> None:
            self.dep = dep

    ConsumerService.__init__.__annotations__["dep"] = UnregisteredDep

    @Module(providers=[ConsumerService])
    class IncompleteModule:
        pass

    app = AppFactory.create(IncompleteModule)
    with pytest.raises(ProviderNotFoundException):
        app.resolve(ConsumerService)
