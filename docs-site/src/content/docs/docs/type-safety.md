---
title: Strict DTOs & Typed Responses
description: Strict Pydantic v2 DTOs, camelCase JSON aliasing, ApiResponse[T], and PEP 561 py.typed.
---

## `BaseDTO` & `ImmutableDTO`

`BaseDTO` enforces `strict=True`, `extra="forbid"`, `from_attributes=True`, `populate_by_name=True`, `str_strip_whitespace=True`, and automatic `camelCase` JSON aliasing:

```python
from nestapi_framework import BaseDTO, ImmutableDTO


class UserCreateDTO(BaseDTO):
    first_name: str
    age: int


class UserReadDTO(ImmutableDTO):  # frozen=True
    first_name: str
    age: int


# Accepts camelCase JSON and strips whitespace
dto = UserCreateDTO.model_validate({"firstName": "  Ada  ", "age": 30})
assert dto.first_name == "Ada"
assert dto.model_dump(by_alias=True) == {"firstName": "Ada", "age": 30}
```

## Typed Envelopes (`ApiResponse[T]` & `ErrorResponse`)

```python
from nestapi_framework import ApiResponse, Controller, Get


@Controller("/users")
class UsersController:
    @Get("/me")
    async def me(self) -> ApiResponse[UserReadDTO]:
        return ApiResponse(data=UserReadDTO(first_name="Grace", age=40))
```

Malformed return payloads fail fast with FastAPI's `ResponseValidationError` instead of leaking unvalidated dicts.
