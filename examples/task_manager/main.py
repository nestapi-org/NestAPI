from __future__ import annotations

from nestapi_framework import AppFactory, MiddlewareConsumer, Module, NestModule

from .auth import RequestIdMiddleware
from .tasks_module import TasksModule


@Module(
    imports=[TasksModule],
    providers=[RequestIdMiddleware],
)
class AppModule(NestModule):
    def configure(self, consumer: MiddlewareConsumer) -> None:
        consumer.apply(RequestIdMiddleware).for_routes("*")


app = AppFactory.create(AppModule, title="Task Manager API", version="0.1.0")
fastapi_app = app.get_fastapi_instance()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
