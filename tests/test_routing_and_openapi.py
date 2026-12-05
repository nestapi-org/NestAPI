from __future__ import annotations

from fastapi import Header, Query, Request, Response
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from nestapi_framework import (
    AppFactory,
    Controller,
    Delete,
    Get,
    Injectable,
    Module,
    Patch,
    Post,
    Put,
)


class ItemCreate(BaseModel):
    name: str = Field(..., min_length=2)
    price: float = Field(..., gt=0)


class ItemResponse(BaseModel):
    id: int
    name: str
    price: float
    tag: str | None = None


@Injectable()
class ItemsService:
    def __init__(self) -> None:
        self._items: dict[int, ItemResponse] = {}

    def create(self, item_id: int, dto: ItemCreate, tag: str | None) -> ItemResponse:
        item = ItemResponse(id=item_id, name=dto.name, price=dto.price, tag=tag)
        self._items[item_id] = item
        return item


@Controller("/items", tags=["Items"])
class ItemsController:
    def __init__(self, service: ItemsService) -> None:
        self._service = service

    @Post("/{item_id}", status_code=201, summary="Create an item")
    async def create_item(
        self,
        item_id: int,
        body: ItemCreate,
        tag: str | None = Query(default=None),
        x_trace: str | None = Header(default=None),
        response: Response = None,  # type: ignore[assignment]
    ) -> ItemResponse:
        if x_trace and response is not None:
            response.headers["X-Trace"] = x_trace
        return self._service.create(item_id, body, tag)

    @Get("/{item_id}")
    async def get_item(self, item_id: int, request: Request) -> dict[str, object]:
        return {"id": item_id, "method": request.method}

    @Put("/{item_id}")
    async def replace_item(self, item_id: int, body: ItemCreate) -> ItemResponse:
        return self._service.create(item_id, body, "put")

    @Patch("/{item_id}")
    async def update_item(self, item_id: int) -> dict[str, int]:
        return {"updated": item_id}

    @Delete("/{item_id}")
    async def delete_item(self, item_id: int) -> dict[str, int]:
        return {"deleted": item_id}


@Module(controllers=[ItemsController], providers=[ItemsService])
class ItemsModule:
    pass


def test_http_methods_and_native_fastapi_params() -> None:
    app = AppFactory.create(ItemsModule, title="Items API")
    client = TestClient(app.get_fastapi_instance())

    # POST with path, query, header, Pydantic body, Response
    res = client.post(
        "/items/42?tag=featured",
        json={"name": "Keyboard", "price": 99.5},
        headers={"X-Trace": "trace-123"},
    )
    assert res.status_code == 201
    assert res.headers["X-Trace"] == "trace-123"
    assert res.json() == {"id": 42, "name": "Keyboard", "price": 99.5, "tag": "featured"}

    # Pydantic validation error (price <= 0)
    bad_res = client.post("/items/43", json={"name": "A", "price": -5})
    assert bad_res.status_code == 422

    # GET with Request injection
    get_res = client.get("/items/42")
    assert get_res.status_code == 200
    assert get_res.json() == {"id": 42, "method": "GET"}

    # PUT, PATCH, DELETE
    assert client.put("/items/1", json={"name": "Mouse", "price": 25}).status_code == 200
    assert client.patch("/items/1").json() == {"updated": 1}
    assert client.delete("/items/1").json() == {"deleted": 1}


def test_openapi_schema_generation() -> None:
    app = AppFactory.create(ItemsModule, title="Items API")
    client = TestClient(app.get_fastapi_instance())

    schema = client.get("/openapi.json").json()
    assert "/items/{item_id}" in schema["paths"]
    post_op = schema["paths"]["/items/{item_id}"]["post"]
    assert post_op["summary"] == "Create an item"
    assert post_op["tags"] == ["Items"]
    assert "requestBody" in post_op

    # Ensure ItemCreate & ItemResponse schemas are registered
    components = schema["components"]["schemas"]
    assert "ItemCreate" in components
    assert "ItemResponse" in components
