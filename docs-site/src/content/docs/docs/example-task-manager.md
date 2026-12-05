---
title: Task Manager Example
description: End-to-end CRUD API example in examples/task_manager/.
---

The repository includes a complete working CRUD API in `examples/task_manager/` demonstrating:

- **Feature Modules**: `TasksModule` imported into `AppModule`
- **DTOs**: `CreateTaskDto`, `UpdateTaskDto`, `TaskOut` (`examples/task_manager/schemas.py`)
- **AOP Lifecycle**:
  - `ApiKeyGuard` (`X-API-Key: secret-key`)
  - `TimingInterceptor` (measures handler duration)
  - `ValueErrorFilter` (`@Catch(ValueError)` returning structured 400 JSON)
  - `RequestIdMiddleware` (applied to `"*"` via `AppModule.configure(consumer)`)

## Running the Example

```bash
uvicorn examples.task_manager.main:fastapi_app --reload
```

Then open `http://127.0.0.1:8000/docs` to test `GET /tasks/`, `POST /tasks/`, `PATCH /tasks/{task_id}`, and `DELETE /tasks/{task_id}`.
