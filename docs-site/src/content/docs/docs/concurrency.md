---
title: Async Context & Concurrency
description: contextvars-backed RequestContext, AsyncTaskRunner, @Timeout, @Retry, and @RunInThreadPool.
---

## `RequestContext` & `RequestContextMiddleware`

`AppFactory.create()` automatically installs `RequestContextMiddleware` as the outermost ASGI middleware. Every request gets an isolated `contextvars.ContextVar` holding:

- `RequestContext.get_request_id()` (reads `X-Request-ID` or generates a UUID)
- `RequestContext.get_user()` / `RequestContext.set_user(user)`
- `RequestContext.get_transaction()` / `RequestContext.set_transaction(tx)`
- `RequestContext.get_query_metrics()`

## Structured Concurrency (`AsyncTaskRunner`)

`AsyncTaskRunner` wraps Python 3.11+ `asyncio.TaskGroup` so sibling tasks are cancelled immediately if any task fails:

```python
from nestapi_framework import AsyncTaskRunner

results = await AsyncTaskRunner.gather_all(fetch_user(1), fetch_orders(1))
```

## Resilience & Event-Loop Decorators

```python
from nestapi_framework import Retry, RunInThreadPool, Timeout


@Timeout(2.5)  # Raises 504 GatewayTimeoutException on expiry
@Retry(max_attempts=3, backoff=0.1, exceptions=(OSError,))
async def fetch_remote() -> dict[str, str]:
    return {"status": "ok"}


@RunInThreadPool  # Offloads blocking sync work via anyio.to_thread.run_sync
def compute_heavy_hash(data: bytes) -> str:
    return data.hex()
```
