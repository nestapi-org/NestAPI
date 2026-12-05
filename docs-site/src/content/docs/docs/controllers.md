---
title: Controllers & Routing
description: Class-based controllers with full FastAPI parameter injection and OpenAPI generation.
---

Controllers handle incoming HTTP requests using `@Controller` and route method decorators (`@Get`, `@Post`, `@Put`, `@Patch`, `@Delete`).

## Native FastAPI Parameter Injection

`RouterAdapter` preserves exact method signatures and resolved type annotations so FastAPI's `Query`, `Header`, `Request`, `Response`, Pydantic v2 models, and `/openapi.json` schema generation work natively:

```python
from fastapi import Header, Query, Request, Response
from pydantic import BaseModel, Field
from nestapi_framework import Controller, Delete, Get, Patch, Post, Put


class ItemCreate(BaseModel):
    name: str = Field(..., min_length=2)
    price: float = Field(..., gt=0)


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
        response: Response | None = None,
    ) -> ItemCreate:
        if x_trace and response is not None:
            response.headers["X-Trace"] = x_trace
        return body

    @Get("/{item_id}")
    async def get_item(self, item_id: int, request: Request) -> dict[str, object]:
        return {"id": item_id, "method": request.method}

    @Put("/{item_id}")
    async def replace_item(self, item_id: int, body: ItemCreate) -> ItemCreate:
        return body

    @Patch("/{item_id}")
    async def update_item(self, item_id: int) -> dict[str, int]:
        return {"updated": item_id}

    @Delete("/{item_id}")
    async def delete_item(self, item_id: int) -> dict[str, int]:
        return {"deleted": item_id}
```
