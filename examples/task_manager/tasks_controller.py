from __future__ import annotations

from fastapi import Query

from nestapi_framework import (
    Controller,
    Delete,
    Get,
    Patch,
    Post,
    UseFilters,
    UseGuards,
    UseInterceptors,
)

from .auth import ApiKeyGuard, TimingInterceptor, ValueErrorFilter
from .schemas import CreateTaskDto, TaskOut, UpdateTaskDto
from .tasks_service import TasksService


@Controller("/tasks", tags=["Tasks"])
@UseInterceptors(TimingInterceptor)
@UseFilters(ValueErrorFilter)
class TasksController:
    def __init__(self, tasks_service: TasksService) -> None:
        self._tasks_service = tasks_service

    @Get("/")
    async def list_tasks(
        self,
        completed: bool | None = Query(default=None, description="Filter by completion status"),
    ) -> list[TaskOut]:
        return self._tasks_service.list_tasks(completed=completed)

    @Get("/{task_id}")
    async def get_task(self, task_id: int) -> TaskOut:
        if task_id <= 0:
            raise ValueError("task_id must be positive")
        return self._tasks_service.get_task(task_id)

    @Post("/", status_code=201)
    @UseGuards(ApiKeyGuard)
    async def create_task(self, body: CreateTaskDto) -> TaskOut:
        return self._tasks_service.create_task(body)

    @Patch("/{task_id}")
    @UseGuards(ApiKeyGuard)
    async def update_task(self, task_id: int, body: UpdateTaskDto) -> TaskOut:
        return self._tasks_service.update_task(task_id, body)

    @Delete("/{task_id}")
    @UseGuards(ApiKeyGuard)
    async def delete_task(self, task_id: int) -> dict[str, bool]:
        return self._tasks_service.delete_task(task_id)
