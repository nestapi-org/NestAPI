# Contributing to NestAPI

Thank you for your interest in contributing to **NestAPI**! We welcome bug reports, feature requests, documentation improvements, and pull requests.

## Development Setup

1. Clone the repository and create a virtual environment:
   ```bash
   git clone https://github.com/nestapi/nestapi.git
   cd nestapi
   python -m venv .venv
   source .venv/bin/activate
   ```

2. Install the package in editable mode with development dependencies:
   ```bash
   pip install -e ".[dev]"
   ```

3. Run linters, type checks, and tests:
   ```bash
   ruff check .
   ruff format --check .
   mypy src
   pytest
   ```

## Code Style & Standards

- **Strict Typing**: All public APIs and core internals must pass `mypy --strict`.
- **Formatting & Linting**: Code is formatted and linted with `ruff` (line length 100, Python 3.11+ syntax).
- **Testing**: Every new feature or bug fix should include unit/integration tests under `tests/`.
- **Commits**: Use clear, descriptive commit messages (Conventional Commits recommended, e.g. `feat(di): support async factory providers`).

## Pull Request Process

1. Create a feature branch from `main`.
2. Ensure all CI checks (`ruff`, `mypy`, `pytest`) pass locally.
3. Open a Pull Request describing the motivation and changes.
