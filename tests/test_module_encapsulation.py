from __future__ import annotations

import pytest

from nestapi_framework import (
    AppFactory,
    CircularDependencyException,
    Injectable,
    Module,
    ProviderNotFoundException,
)


@Injectable()
class PublicService:
    def ping(self) -> str:
        return "pong"


@Injectable()
class PrivateService:
    pass


@Module(
    providers=[PublicService, PrivateService],
    exports=[PublicService],
)
class SharedModule:
    pass


@Injectable()
class FeatureService:
    def __init__(self, pub: PublicService) -> None:
        self.pub = pub


@Module(
    imports=[SharedModule],
    providers=[FeatureService],
)
class FeatureModule:
    pass


def test_module_encapsulation_allows_exported_and_blocks_private() -> None:
    @Module(imports=[FeatureModule])
    class AppModule:
        pass

    app = AppFactory.create(AppModule)
    feat = app.resolve(FeatureService, module_cls=FeatureModule)
    assert feat.pub.ping() == "pong"

    # PrivateService is not exported by SharedModule, so FeatureModule cannot resolve it
    with pytest.raises(ProviderNotFoundException):
        app.resolve(PrivateService, module_cls=FeatureModule)


def test_shared_singleton_across_importing_modules() -> None:
    @Injectable()
    class ConsumerOne:
        def __init__(self, pub: PublicService) -> None:
            self.pub = pub

    @Injectable()
    class ConsumerTwo:
        def __init__(self, pub: PublicService) -> None:
            self.pub = pub

    @Module(imports=[SharedModule], providers=[ConsumerOne])
    class ModOne:
        pass

    @Module(imports=[SharedModule], providers=[ConsumerTwo])
    class ModTwo:
        pass

    @Module(imports=[ModOne, ModTwo])
    class RootModule:
        pass

    app = AppFactory.create(RootModule)
    c1 = app.resolve(ConsumerOne, module_cls=ModOne)
    c2 = app.resolve(ConsumerTwo, module_cls=ModTwo)
    assert c1.pub is c2.pub


def test_module_reexport() -> None:
    @Module(imports=[SharedModule], exports=[SharedModule])
    class ReexportModule:
        pass

    @Injectable()
    class DownstreamService:
        def __init__(self, pub: PublicService) -> None:
            self.pub = pub

    @Module(imports=[ReexportModule], providers=[DownstreamService])
    class DownstreamModule:
        pass

    app = AppFactory.create(DownstreamModule)
    svc = app.resolve(DownstreamService)
    assert svc.pub.ping() == "pong"


def test_circular_module_dependency_raises() -> None:
    @Module()
    class ModA:
        pass

    @Module(imports=[ModA])
    class ModB:
        pass

    # Create cycle ModA -> ModB -> ModA
    ModA.__nestapi_module__ = type(ModA.__nestapi_module__)(  # type: ignore[attr-defined]
        imports=(ModB,),
        controllers=(),
        providers=(),
        exports=(),
    )

    with pytest.raises(CircularDependencyException) as exc_info:
        AppFactory.create(ModA)

    assert "ModA" in str(exc_info.value)
    assert "ModB" in str(exc_info.value)
