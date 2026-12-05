---
title: Modules (@Module)
description: Organize your application into encapsulated feature modules with @Module.
---

Modules are the fundamental organizational unit in NestAPI. Every application has a root module (commonly `AppModule`) and any number of feature modules.

## `@Module` Decorator

```python
from nestapi_framework import Module


@Module(
    imports=[DatabaseModule, UsersModule],
    controllers=[OrdersController],
    providers=[OrdersService],
    exports=[OrdersService],
)
class OrdersModule:
    pass
```

### Encapsulation Rules

- **Own Providers**: Listed in `providers=[...]` are private to that module by default.
- **Exports**: Only tokens listed in `exports=[...]` are visible to other modules that import this module.
- **Re-exporting Modules**: You can re-export an imported module by listing the module class in `exports=[SharedModule]`.
- **Shared Singletons**: When two modules import `SharedModule`, they share the exact same `Scope.SINGLETON` instance owned by `SharedModule`.

## Circular Module Detection

`ModuleLoader` traverses the module graph in topological order during `AppFactory.create()` and raises `CircularDependencyException` with the full cycle path (e.g. `ModA -> ModB -> ModA`) if a circular import is detected.
