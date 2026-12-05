from __future__ import annotations

import inspect
import sys
import types
from typing import Any, TypeVar, Union, cast, get_args, get_origin, get_type_hints, overload

from nestapi_framework.common.enums import Scope
from nestapi_framework.common.exceptions import (
    CircularDependencyException,
    ProviderNotFoundException,
)
from nestapi_framework.common.interfaces import ClassProvider, FactoryProvider, ValueProvider
from nestapi_framework.core.module_loader import ModuleRef, ProviderBinding

T = TypeVar("T")


def _unwrap_optional_type(annotation: Any) -> Any:
    """If `annotation` is `T | None` / `Optional[T]`, return `T`; otherwise return `annotation`."""
    origin = get_origin(annotation)
    if origin is Union or isinstance(annotation, types.UnionType):
        non_none = [arg for arg in get_args(annotation) if arg is not type(None)]
        if len(non_none) == 1:
            return non_none[0]
    return annotation


def _get_type_hints_safe(target: Any) -> dict[str, Any]:
    """Resolve type hints on a callable, falling back to raw annotations on NameError."""
    try:
        globalns = getattr(sys.modules.get(target.__module__), "__dict__", None)
        return get_type_hints(target, globalns=globalns, include_extras=False)
    except Exception:
        raw: dict[str, Any] = getattr(target, "__annotations__", {})
        return dict(raw)


class DIContainer:
    """Type-hint-driven Inversion of Control (IoC) Dependency Injection Container."""

    def __init__(self) -> None:
        self._singletons: dict[ProviderBinding, Any] = {}

    @overload
    def resolve(
        self,
        token: type[T],
        module_ref: ModuleRef,
        *,
        request_cache: dict[Any, Any] | None = None,
        resolving_stack: tuple[Any, ...] = (),
    ) -> T: ...

    @overload
    def resolve(
        self,
        token: Any,
        module_ref: ModuleRef,
        *,
        request_cache: dict[Any, Any] | None = None,
        resolving_stack: tuple[Any, ...] = (),
    ) -> Any: ...

    def resolve(
        self,
        token: Any,
        module_ref: ModuleRef,
        *,
        request_cache: dict[Any, Any] | None = None,
        resolving_stack: tuple[Any, ...] = (),
    ) -> Any:
        """Resolve a provider token within the visibility scope of `module_ref`."""
        binding = module_ref.visible_providers.get(token)
        if binding is None:
            raise ProviderNotFoundException(token, module_ref.name)
        return self._resolve_binding(
            binding,
            request_cache=request_cache,
            resolving_stack=resolving_stack,
        )

    def instantiate_class(
        self,
        cls: type[T],
        module_ref: ModuleRef,
        *,
        request_cache: dict[Any, Any] | None = None,
        resolving_stack: tuple[Any, ...] = (),
    ) -> T:
        """Instantiate an arbitrary class (e.g. Controller, Guard, Interceptor) with DI."""
        if cls in resolving_stack:
            cycle_start = resolving_stack.index(cls)
            cycle = [getattr(t, "__name__", repr(t)) for t in [*resolving_stack[cycle_start:], cls]]
            raise CircularDependencyException(cycle, kind="provider dependency")

        next_stack = (*resolving_stack, cls)
        return cast(
            T,
            self._instantiate_provider_class(
                cls,
                module_ref,
                request_cache=request_cache,
                resolving_stack=next_stack,
            ),
        )

    def _resolve_binding(
        self,
        binding: ProviderBinding,
        *,
        request_cache: dict[Any, Any] | None = None,
        resolving_stack: tuple[Any, ...] = (),
    ) -> Any:
        if binding.scope == Scope.SINGLETON and binding in self._singletons:
            return self._singletons[binding]

        if (
            binding.scope == Scope.REQUEST
            and request_cache is not None
            and binding in request_cache
        ):
            return request_cache[binding]

        if binding.token in resolving_stack:
            cycle_start = resolving_stack.index(binding.token)
            cycle = [
                getattr(t, "__name__", repr(t))
                for t in [*resolving_stack[cycle_start:], binding.token]
            ]
            raise CircularDependencyException(cycle, kind="provider dependency")

        next_stack = (*resolving_stack, binding.token)
        provider = binding.provider

        if isinstance(provider, ValueProvider):
            instance = provider.use_value
        elif isinstance(provider, FactoryProvider):
            deps = [
                self.resolve(
                    dep_token,
                    binding.owner_module,
                    request_cache=request_cache,
                    resolving_stack=next_stack,
                )
                for dep_token in provider.inject
            ]
            instance = provider.use_factory(*deps)
        elif isinstance(provider, ClassProvider):
            # Pass resolving_stack (not next_stack) so instantiate_class appends use_class,
            # or check binding.token vs use_class cleanly.
            instance = self._instantiate_provider_class(
                provider.use_class,
                binding.owner_module,
                request_cache=request_cache,
                resolving_stack=next_stack,
            )
        else:
            raise ProviderNotFoundException(binding.token, binding.owner_module.name)

        if binding.scope == Scope.SINGLETON:
            self._singletons[binding] = instance
        elif binding.scope == Scope.REQUEST and request_cache is not None:
            request_cache[binding] = instance

        return instance

    def _instantiate_provider_class(
        self,
        cls: type[Any],
        module_ref: ModuleRef,
        *,
        request_cache: dict[Any, Any] | None = None,
        resolving_stack: tuple[Any, ...] = (),
    ) -> Any:
        init_fn = cls.__init__
        if init_fn is object.__init__:
            return cls()

        sig = inspect.signature(init_fn)
        hints = _get_type_hints_safe(init_fn)
        kwargs: dict[str, Any] = {}

        for param_name, param in sig.parameters.items():
            if param_name == "self":
                continue
            if param.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
                continue

            dep_type = _unwrap_optional_type(hints.get(param_name, param.annotation))
            if dep_type is inspect.Parameter.empty or dep_type is Any or isinstance(dep_type, str):
                if param.default is not inspect.Parameter.empty:
                    continue
                raise ProviderNotFoundException(param_name, module_ref.name)

            if dep_type in module_ref.visible_providers:
                kwargs[param_name] = self.resolve(
                    dep_type,
                    module_ref,
                    request_cache=request_cache,
                    resolving_stack=resolving_stack,
                )
            elif param.default is not inspect.Parameter.empty:
                continue
            else:
                raise ProviderNotFoundException(dep_type, module_ref.name)

        return cls(**kwargs)
