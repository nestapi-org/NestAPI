from __future__ import annotations

from nestapi_framework import Injectable, NotFoundException

from .schemas import CreateTaskDto, TaskOut, UpdateTaskDto


@Injectable()
class TasksService:
    """In-memory task repository & business logic service."""

    def __init__(self) -> None:
        self._tasks: dict[int, TaskOut] = {}
        self._next_id = 1

    def list_tasks(self, completed: bool | None = None) -> list[TaskOut]:
        tasks = list(self._tasks.values())
        if completed is not None:
            tasks = [t for t in tasks if t.completed is completed]
        return tasks

    def get_task(self, task_id: int) -> TaskOut:
        task = self._tasks.get(task_id)
        if task is None:
            raise NotFoundException(f"Task {task_id} not found")
        return task

    def create_task(self, dto: CreateTaskDto) -> TaskOut:
        task = TaskOut(
            id=self._next_id,
            title=dto.title,
            description=dto.description,
            completed=False,
        )
        self._tasks[self._next_id] = task
        self._next_id += 1
        return task

    def update_task(self, task_id: int, dto: UpdateTaskDto) -> TaskOut:
        existing = self.get_task(task_id)
        updated = existing.model_copy(
            update={k: v for k, v in dto.model_dump().items() if v is not None}
        )
        self._tasks[task_id] = updated
        return updated

    def delete_task(self, task_id: int) -> dict[str, bool]:
        self.get_task(task_id)
        del self._tasks[task_id]
        return {"deleted": True}
