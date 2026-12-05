---
title: CLI Scaffolding
description: Scaffold projects, modules, controllers, and services with the NestAPI CLI.
---

Installing `nestapi-framework` registers both `nestapi` and `nestapi-framework` console scripts.

## Create a New Project

```bash
nestapi new my-service
```

This generates:

- `my-service/pyproject.toml` (pre-configured with `nestapi-framework>=0.1.0`)
- `my-service/my_service/app_module.py`
- `my-service/my_service/app_controller.py`
- `my-service/my_service/app_service.py`
- `my-service/main.py`

## Generate Resources

```bash
# Generate a full module (users_module.py, users_controller.py, users_service.py)
nestapi g module users

# Generate an individual controller or service
nestapi g controller orders
nestapi g service orders
```

You can pass `--path` / `-p` to target a specific directory:

```bash
nestapi g module billing --path src/app
```
