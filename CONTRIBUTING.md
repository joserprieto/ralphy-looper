# Contributing to Ralph Orchestrator

Thank you for your interest in contributing! This guide will help you get started.

## Prerequisites

- **Python 3.11+** — Runtime and development
- **Poetry** — Dependency management (`pip install poetry`)
- **Node.js 18+** — Required for releases (`npx commit-and-tag-version`). Optional for development.

## Development Setup

```bash
# Clone and install
git clone https://github.com/joserprieto/ralph-orchestrator.git
cd ralph-orchestrator
poetry install

# Install Node.js dependencies (for releases)
npm install

# Install Git hooks (required)
make hooks/install

# Verify setup
make qa
```

> **Important**: `make hooks/install` sets up pre-commit and pre-push hooks that enforce code quality automatically.
> See [docs/conventions/hooks.md](docs/conventions/hooks.md) for details.

## Development Workflow

1. Create a feature branch from `main`
2. Write tests first (TDD is mandatory)
3. Implement the feature
4. Run `make qa` (lint + typecheck + test)
5. Commit using Conventional Commits
6. Open a Pull Request

## Commit Convention

We use [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <description>

[optional body]

[optional footer(s)]
```

### Types

| Type       | Description                             |
|------------|-----------------------------------------|
| `feat`     | New feature                             |
| `fix`      | Bug fix                                 |
| `docs`     | Documentation only                      |
| `style`    | Formatting, no code change              |
| `refactor` | Code change that neither fixes nor adds |
| `perf`     | Performance improvement                 |
| `test`     | Adding or correcting tests              |
| `build`    | Build system or dependencies            |
| `ci`       | CI configuration                        |
| `chore`    | Other changes (maintenance)             |

### Scopes

| Scope          | Description              |
|----------------|--------------------------|
| `orchestrator` | Core orchestration logic |
| `backend`      | Backend adapters         |
| `cli`          | CLI interface            |
| `config`       | Configuration loading    |
| `state`        | State persistence        |
| `ports`        | Port definitions         |
| `deps`         | Dependencies             |

### Examples

```
feat(backend): add async execution support
fix(orchestrator): handle empty output from backend
docs(adr): add ADR-007 asyncio decision
test(backend): add contract tests for async backends
```

## Testing

```bash
make test            # All tests
make test/unit       # Unit tests only
make test/integration # Integration tests only
make test/contract   # Contract tests
make test/smoke      # Smoke tests
make test/cov        # Tests with coverage
```

### Testing Principles

- **TDD mandatory**: Write tests before implementation
- **Use mothers/fakers**: All tests must use test mothers for object creation
- **Mock external deps**: No test should depend on external services
- **Port-based mocking**: Mock at port boundaries, not implementation details

See [docs/conventions/testing.md](docs/conventions/testing.md) for the full testing strategy and pyramid.

## Git Hooks

The project uses [pre-commit](https://pre-commit.com/) to run quality checks automatically:

| Stage          | What runs                                                                 | When               |
|----------------|---------------------------------------------------------------------------|--------------------|
| **pre-commit** | trailing whitespace, end-of-file, YAML/TOML check, ruff lint, ruff format | Every `git commit` |
| **pre-push**   | `make qa/pre-push` (lint + typecheck + all 157 tests)                     | Every `git push`   |

```bash
# Install hooks (do this once after cloning)
make hooks/install

# Run hooks manually on all files
poetry run pre-commit run --all-files

# If ruff-format fails, auto-format and re-commit
poetry run ruff format ralph/ tests/
```

See [docs/conventions/hooks.md](docs/conventions/hooks.md) for full configuration and troubleshooting.

## Code Quality

```bash
make lint            # Run ruff linter
make lint/fix        # Auto-fix lint issues
make format          # Format code with ruff
make typecheck       # Run mypy (strict mode)
make qa              # All checks: lint + typecheck + test
make qa/pre-push     # Full CI pipeline locally
```

## Architecture

Ralph follows **Clean Architecture** (pragmatic) with:

- **Hexagonal (Ports & Adapters)** — Contracts define boundaries, implementations are pluggable
- **Dependency Inversion** — Core logic depends on ports, not on adapters

### Key Rules

1. **Ports** (`ralph/ports/`) define contracts — never import adapters
2. **Adapters** (`ralph/adapters/`) implement ports — may import ports
3. **App** (`ralph/app/`) contains business logic — depends only on ports
4. **No circular imports** — dependency flow is always inward

## Pull Request Checklist

- [ ] Tests written first (TDD)
- [ ] All tests pass (`make qa`)
- [ ] mypy strict passes
- [ ] Conventional Commit messages used
- [ ] ADR created if architectural decision involved
- [ ] Documentation updated if user-facing change

## Release Process

Releases are managed via `commit-and-tag-version`:

```bash
make release/dry-run  # Preview what would happen
make release/patch    # 0.3.0 -> 0.3.1
make release/minor    # 0.3.0 -> 0.4.0
make release/major    # 0.3.0 -> 1.0.0
```

See [docs/conventions/releases.md](docs/conventions/releases.md) for details.
