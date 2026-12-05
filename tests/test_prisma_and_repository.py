from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from nestapi_framework import (
    AppFactory,
    BaseRepository,
    Controller,
    Get,
    Injectable,
    Module,
    Post,
    PrismaModule,
    PrismaService,
    Transactional,
)


class FakeUserDelegate:
    def __init__(self, store: dict[int, dict[str, Any]], tx_active: bool = False) -> None:
        self._store = store
        self._tx_active = tx_active
        self._next_id = max(store.keys(), default=0) + 1

    async def find_unique(self, **kwargs: Any) -> dict[str, Any] | None:
        uid = kwargs["where"]["id"]
        return self._store.get(uid)

    async def find_many(self, **kwargs: Any) -> list[dict[str, Any]]:
        return list(self._store.values())

    async def create(self, **kwargs: Any) -> dict[str, Any]:
        uid = self._next_id
        self._next_id += 1
        record = {"id": uid, **kwargs["data"], "tx": self._tx_active}
        self._store[uid] = record
        return record

    async def update(self, **kwargs: Any) -> dict[str, Any]:
        uid = kwargs["where"]["id"]
        self._store[uid] = {**self._store[uid], **kwargs["data"]}
        return self._store[uid]

    async def delete(self, **kwargs: Any) -> dict[str, Any]:
        uid = kwargs["where"]["id"]
        return self._store.pop(uid)

    async def count(self, **kwargs: Any) -> int:
        name = kwargs.get("where", {}).get("name")
        if name is None:
            return len(self._store)
        return sum(1 for v in self._store.values() if v.get("name") == name)


class FakePrismaClient:
    def __init__(self) -> None:
        self.connected = False
        self.disconnected = False
        self._store: dict[int, dict[str, Any]] = {}
        self.user = FakeUserDelegate(self._store, tx_active=False)

    async def connect(self) -> None:
        self.connected = True

    async def disconnect(self) -> None:
        self.disconnected = True

    @asynccontextmanager
    async def tx(self) -> Any:
        snapshot = dict(self._store)
        tx_client = FakePrismaTxClient(self._store)
        try:
            yield tx_client
        except Exception:
            self._store.clear()
            self._store.update(snapshot)
            raise


class FakePrismaTxClient:
    def __init__(self, store: dict[int, dict[str, Any]]) -> None:
        self.user = FakeUserDelegate(store, tx_active=True)


class CreateUserDTO(BaseModel):
    name: str


class UpdateUserDTO(BaseModel):
    name: str | None = None


@Injectable()
class UserRepository(BaseRepository[dict[str, Any], CreateUserDTO, UpdateUserDTO]):
    def __init__(self, prisma: PrismaService) -> None:
        super().__init__(prisma, "user")


@Injectable()
class UserService:
    def __init__(self, prisma: PrismaService, repo: UserRepository) -> None:
        self._prisma = prisma
        self._repo = repo

    @Transactional()
    async def create_two_users(self, fail_second: bool = False) -> list[dict[str, Any]]:
        u1 = await self._repo.create(CreateUserDTO(name="Alice"))
        if fail_second:
            raise RuntimeError("Simulated DB failure")
        u2 = await self._repo.create(CreateUserDTO(name="Bob"))
        return [u1, u2]

    async def list_users(self) -> list[dict[str, Any]]:
        return await self._repo.find_many()


@Controller("/users")
class UsersController:
    def __init__(self, service: UserService) -> None:
        self._service = service

    @Post("/batch")
    async def create_batch(self) -> list[dict[str, Any]]:
        return await self._service.create_two_users()

    @Get("/")
    async def list_all(self) -> list[dict[str, Any]]:
        return await self._service.list_users()


def test_prisma_lifecycle_repository_and_transactional() -> None:
    fake_client = FakePrismaClient()

    @Module(
        imports=[PrismaModule.for_root(log_queries=True, client_factory=lambda: fake_client)],
        controllers=[UsersController],
        providers=[UserRepository, UserService],
    )
    class AppModule:
        pass

    app = AppFactory.create(AppModule)

    with TestClient(app.get_fastapi_instance()) as client:
        assert fake_client.connected is True
        assert fake_client.disconnected is False

        res = client.post("/users/batch")
        assert res.status_code == 200
        users = res.json()
        assert len(users) == 2
        assert users[0]["tx"] is True
        assert users[1]["tx"] is True

        listed = client.get("/users/").json()
        assert len(listed) == 2

    # Lifespan shutdown disconnects PrismaService
    assert fake_client.disconnected is True


@pytest.mark.asyncio
async def test_transactional_rollback_and_repository_crud() -> None:
    fake_client = FakePrismaClient()

    @Module(
        imports=[PrismaModule.for_root(client_factory=lambda: fake_client)],
        providers=[UserRepository, UserService],
    )
    class TxModule:
        pass

    app = AppFactory.create(TxModule)
    svc = app.resolve(UserService)
    repo = app.resolve(UserRepository)

    with pytest.raises(RuntimeError, match="Simulated DB failure"):
        await svc.create_two_users(fail_second=True)

    # Rolled back: no users persisted
    assert await repo.find_many() == []

    # Direct CRUD checks
    created = await repo.create(CreateUserDTO(name="Charlie"))
    assert created["name"] == "Charlie"
    assert await repo.exists({"name": "Charlie"}) is True
    found = await repo.find_by_id(created["id"])
    assert found is not None and found["name"] == "Charlie"
    updated = await repo.update(created["id"], UpdateUserDTO(name="Chuck"))
    assert updated["name"] == "Chuck"
    await repo.delete(created["id"])
    assert await repo.find_by_id(created["id"]) is None
