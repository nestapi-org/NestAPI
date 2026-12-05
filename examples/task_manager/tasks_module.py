from __future__ import annotations

from nestapi_framework import Module

from .auth import ApiKeyGuard, TimingInterceptor
from .tasks_controller import TasksController
from .tasks_service import TasksService


@Module(
    controllers=[TasksController],
    providers=[TasksService, ApiKeyGuard, TimingInterceptor],
    exports=[TasksService],
)
class TasksModule:
    pass
