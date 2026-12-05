from __future__ import annotations

import asyncio

import pytest
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from nestapi_framework import (
    AppFactory,
    BaseDataLoader,
    Controller,
    CursorPageQuery,
    Get,
    Injectable,
    Module,
    NPlusOneDetectedException,
    PaginatedResponse,
    QueryProfilerInterceptor,
    RequestContext,
    Scope,
    UseInterceptors,
)


@Injectable(scope=Scope.REQUEST)
class UserBatchLoader(BaseDataLoader[int, dict[str, object]]):
    batch_calls: list[list[int]] = []

    async def batch_load_fn(self, keys: list[int]) -> dict[int, dict[str, object]]:
        UserBatchLoader.batch_calls.append(list(keys))
        return {k: {"id": k, "name": f"User-{k}"} for k in keys}


@Controller("/loader")
class LoaderController:
    def __init__(self, loader: UserBatchLoader) -> None:
        self._loader = loader

    @Get("/batch")
    async def load_users(self) -> list[dict[str, object] | None]:
        # Coalesces duplicate/multiple loads in the same tick into one batch_load_fn call
        results = await asyncio.gather(
            self._loader.load(1), self._loader.load(2), self._loader.load(1)
        )
        return list(results)


def test_request_scoped_dataloader_coalesces_single_tick() -> None:
    UserBatchLoader.batch_calls.clear()

    @Module(controllers=[LoaderController], providers=[UserBatchLoader])
    class LoaderModule:
        pass

    app = AppFactory.create(LoaderModule)
    client = TestClient(app.get_fastapi_instance())

    r1 = client.get("/loader/batch")
    assert r1.status_code == 200
    assert r1.json() == [
        {"id": 1, "name": "User-1"},
        {"id": 2, "name": "User-2"},
        {"id": 1, "name": "User-1"},
    ]
    assert UserBatchLoader.batch_calls == [[1, 2]]

    # Second request gets a fresh Scope.REQUEST loader instance
    r2 = client.get("/loader/batch")
    assert r2.status_code == 200
    assert len(UserBatchLoader.batch_calls) == 2


@Controller("/profiled")
class ProfiledController:
    @Get("/ok")
    @UseInterceptors(QueryProfilerInterceptor(max_queries=5, max_duplicates=3, strict=True))
    async def ok(self) -> JSONResponse:
        metrics = RequestContext.get_query_metrics()
        assert metrics is not None
        metrics.record("SELECT 1", 1.2)
        return JSONResponse(content={"ok": True})

    @Get("/n-plus-one")
    @UseInterceptors(QueryProfilerInterceptor(max_queries=5, max_duplicates=3, strict=True))
    async def n_plus_one(self) -> dict[str, bool]:
        metrics = RequestContext.get_query_metrics()
        assert metrics is not None
        for _ in range(4):
            metrics.record("SELECT * FROM posts WHERE user_id = ?", 0.5)
        return {"ok": True}


def test_query_profiler_and_n_plus_one_detection() -> None:
    @Module(controllers=[ProfiledController])
    class ProfilerModule:
        pass

    app = AppFactory.create(ProfilerModule)
    client = TestClient(app.get_fastapi_instance())

    ok_res = client.get("/profiled/ok")
    assert ok_res.status_code == 200
    assert ok_res.headers["X-DB-Query-Count"] == "1"

    with pytest.raises(NPlusOneDetectedException) as exc_info:
        client.get("/profiled/n-plus-one")
    assert exc_info.value.total_queries == 4


def test_cursor_pagination_dtos() -> None:
    q = CursorPageQuery(cursor="abc", limit=10)
    assert q.cursor == "abc"
    assert q.limit == 10

    page = PaginatedResponse[str](items=["a", "b"], next_cursor="b", has_more=True)
    dumped = page.model_dump(by_alias=True)
    assert dumped["nextCursor"] == "b"
    assert dumped["hasMore"] is True
