from __future__ import annotations

from pydantic import BaseModel, Field


class CreateTaskDto(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)


class UpdateTaskDto(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    completed: bool | None = None


class TaskOut(BaseModel):
    id: int
    title: str
    description: str | None = None
    completed: bool = False
