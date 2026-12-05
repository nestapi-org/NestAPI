---
title: Dependency Injection (@Injectable)
description: Type-hint-driven IoC container with Singleton, Request, and Transient scopes.
---

NestAPI resolves constructor (`__init__`) dependencies automatically using Python's `inspect.signature` and `typing.get_type_hints` — no manual `Depends()` boilerplate required.

## Provider Scopes

```python
from nestapi_framework import Injectable, Scope


@Injectable(scope=Scope.SINGLETON)  # Default: one shared instance
class ConfigService:
    pass


@Injectable(scope=Scope.REQUEST)  # Fresh instance per HTTP request
class RequestAuditService:
    pass


@Injectable(scope=Scope.TRANSIENT)  # Fresh instance on every injection
class CorrelationToken:
    pass
```

## Custom Providers & Interface Binding

### `ClassProvider` (ABC / Interface Binding)

```python
from abc import ABC, abstractmethod
from nestapi_framework import ClassProvider, Injectable, Module


class Mailer(ABC):
    @abstractmethod
    def send(self, to: str, body: str) -> None: ...


@Injectable()
class SmtpMailer(Mailer):
    def send(self, to: str, body: str) -> None:
        print(f"Sending to {to}")


@Module(
    providers=[ClassProvider(provide=Mailer, use_class=SmtpMailer)],
    exports=[Mailer],
)
class MailModule:
    pass
```

### `ValueProvider` & `FactoryProvider`

```python
from nestapi_framework import FactoryProvider, Module, ValueProvider


@Module(
    providers=[
        ValueProvider(provide=dict, use_value={"env": "production"}),
        FactoryProvider(
            provide=DatabaseClient,
            use_factory=lambda cfg: DatabaseClient(cfg["env"]),
            inject=[dict],
        ),
    ]
)
class CoreModule:
    pass
```

> **Note:** Circular provider dependencies raise `CircularDependencyException`, and missing or unexported dependencies raise `ProviderNotFoundException`.
