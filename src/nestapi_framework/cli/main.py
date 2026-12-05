from __future__ import annotations

from pathlib import Path

import typer

app = typer.Typer(
    name="nestapi",
    help="NestAPI CLI — scaffold enterprise-grade FastAPI applications.",
    no_args_is_help=True,
)
generate_app = typer.Typer(
    name="g",
    help="Generate NestAPI resources (module, controller, service).",
    no_args_is_help=True,
)
app.add_typer(generate_app, name="g")
app.add_typer(generate_app, name="generate", hidden=True)


def _to_pascal_case(name: str) -> str:
    parts = name.replace("-", "_").split("_")
    return "".join(part.capitalize() for part in parts if part)


def _to_snake_case(name: str) -> str:
    return name.replace("-", "_").lower()


def _write_if_missing(path: Path, content: str) -> None:
    if path.exists():
        typer.secho(f"Skipped (already exists): {path}", fg=typer.colors.YELLOW)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    typer.secho(f"CREATE {path}", fg=typer.colors.GREEN)


def _service_template(pascal: str, snake: str) -> str:
    return (
        "from __future__ import annotations\n\n"
        "from nestapi_framework import Injectable\n\n\n"
        "@Injectable()\n"
        f"class {pascal}Service:\n"
        f'    """Business logic for {snake}."""\n\n'
        "    def find_all(self) -> list[dict[str, str]]:\n"
        f'        return [{{"resource": "{snake}", "status": "ok"}}]\n'
    )


def _controller_template(pascal: str, snake: str, with_service: bool = False) -> str:
    if with_service:
        return (
            "from __future__ import annotations\n\n"
            "from nestapi_framework import Controller, Get\n\n"
            f"from .{snake}_service import {pascal}Service\n\n\n"
            f'@Controller("/{snake}", tags=["{pascal}"])\n'
            f"class {pascal}Controller:\n"
            f"    def __init__(self, {snake}_service: {pascal}Service) -> None:\n"
            f"        self._{snake}_service = {snake}_service\n\n"
            '    @Get("/")\n'
            "    async def find_all(self) -> list[dict[str, str]]:\n"
            f"        return self._{snake}_service.find_all()\n"
        )
    return (
        "from __future__ import annotations\n\n"
        "from nestapi_framework import Controller, Get\n\n\n"
        f'@Controller("/{snake}", tags=["{pascal}"])\n'
        f"class {pascal}Controller:\n"
        '    @Get("/")\n'
        "    async def index(self) -> dict[str, str]:\n"
        f'        return {{"controller": "{pascal}Controller"}}\n'
    )


def _module_template(pascal: str, snake: str) -> str:
    return (
        "from __future__ import annotations\n\n"
        "from nestapi_framework import Module\n\n"
        f"from .{snake}_controller import {pascal}Controller\n"
        f"from .{snake}_service import {pascal}Service\n\n\n"
        "@Module(\n"
        f"    controllers=[{pascal}Controller],\n"
        f"    providers=[{pascal}Service],\n"
        f"    exports=[{pascal}Service],\n"
        ")\n"
        f"class {pascal}Module:\n"
        "    pass\n"
    )


@app.command("new")
def new_project(
    project_name: str = typer.Argument(..., help="Name of the project directory to create."),
    directory: Path = typer.Option(Path("."), "--dir", "-d", help="Parent directory."),
) -> None:
    """Scaffold a new NestAPI starter project."""
    root = directory / project_name
    pkg = _to_snake_case(project_name)

    _write_if_missing(
        root / "pyproject.toml",
        f"""[build-system]
requires = ["hatchling>=1.21.0"]
build-backend = "hatchling.build"

[project]
name = "{project_name}"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["nestapi-framework>=0.1.0"]
""",
    )
    _write_if_missing(
        root / pkg / "__init__.py",
        "",
    )
    _write_if_missing(
        root / pkg / "app_service.py",
        """from __future__ import annotations

from nestapi_framework import Injectable


@Injectable()
class AppService:
    def get_hello(self) -> dict[str, str]:
        return {"message": "Hello from NestAPI!"}
""",
    )
    _write_if_missing(
        root / pkg / "app_controller.py",
        """from __future__ import annotations

from nestapi_framework import Controller, Get

from .app_service import AppService


@Controller("/", tags=["App"])
class AppController:
    def __init__(self, app_service: AppService) -> None:
        self._app_service = app_service

    @Get("/")
    async def get_hello(self) -> dict[str, str]:
        return self._app_service.get_hello()
""",
    )
    _write_if_missing(
        root / pkg / "app_module.py",
        """from __future__ import annotations

from nestapi_framework import Module

from .app_controller import AppController
from .app_service import AppService


@Module(
    controllers=[AppController],
    providers=[AppService],
)
class AppModule:
    pass
""",
    )
    _write_if_missing(
        root / "main.py",
        f"""from __future__ import annotations

from nestapi_framework import AppFactory

from {pkg}.app_module import AppModule

app = AppFactory.create(AppModule, title="{project_name}")
fastapi_app = app.get_fastapi_instance()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
""",
    )
    typer.secho(f"\nProject '{project_name}' created successfully!", fg=typer.colors.BRIGHT_CYAN)


@generate_app.command("module")
def generate_module(
    name: str = typer.Argument(..., help="Resource name (e.g. users, orders)."),
    path: Path = typer.Option(Path("."), "--path", "-p", help="Base path to generate into."),
) -> None:
    """Generate a module, controller, and service boilerplate."""
    snake = _to_snake_case(name)
    pascal = _to_pascal_case(name)
    target_dir = path / snake

    _write_if_missing(target_dir / "__init__.py", "")
    _write_if_missing(target_dir / f"{snake}_service.py", _service_template(pascal, snake))
    _write_if_missing(
        target_dir / f"{snake}_controller.py",
        _controller_template(pascal, snake, with_service=True),
    )
    _write_if_missing(target_dir / f"{snake}_module.py", _module_template(pascal, snake))


@generate_app.command("controller")
def generate_controller(
    name: str = typer.Argument(..., help="Controller name (e.g. users)."),
    path: Path = typer.Option(Path("."), "--path", "-p", help="Directory to generate into."),
) -> None:
    """Generate a controller boilerplate file."""
    snake = _to_snake_case(name)
    pascal = _to_pascal_case(name)
    _write_if_missing(
        path / f"{snake}_controller.py",
        _controller_template(pascal, snake, with_service=False),
    )


@generate_app.command("service")
def generate_service(
    name: str = typer.Argument(..., help="Service name (e.g. users)."),
    path: Path = typer.Option(Path("."), "--path", "-p", help="Directory to generate into."),
) -> None:
    """Generate a service boilerplate file."""
    snake = _to_snake_case(name)
    pascal = _to_pascal_case(name)
    _write_if_missing(
        path / f"{snake}_service.py",
        _service_template(pascal, snake),
    )


if __name__ == "__main__":
    app()
