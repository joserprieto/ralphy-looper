# Ralph Orchestrator

[![CI](https://github.com/joserprieto/ralph-orchestrator/actions/workflows/ci.yml/badge.svg)](https://github.com/joserprieto/ralph-orchestrator/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Typed](https://img.shields.io/badge/typing-strict-green.svg)](https://mypy-lang.org/)

Full-featured Python orchestrator for AI coding loops with Clean Architecture.

## Features

- **Clean Architecture** - Hexagonal (Ports & Adapters)
- **Multiple Backends** - Claude, Gemini, Codex (Strategy pattern)
- **Async-native** - asyncio-based orchestration with health checks
- **Type Safety** - Full type hints with mypy strict mode
- **CLI** - Typer-based with rich output
- **Testable** - 100+ tests (unit, integration, contract, smoke)
- **Scaffolding** - `ralph init` creates project structure

## Installation

```bash
git clone https://github.com/joserprieto/ralph-orchestrator.git
cd ralph-orchestrator
poetry install
```

## Quick Start

```bash
# Initialize new project
ralph init my-project

# Validate configuration
ralph run ralph.yaml --dry-run

# Run orchestrator
ralph run ralph.yaml

# Show version
ralph version
```

## Configuration

```yaml
version: "1.0.0"

project:
  name: "project-name"
  description: "description"

orchestrator:
  max_iterations: 30
  completion_signal: "LOOP_COMPLETE"
  phase_completion_signal: "PHASE_COMPLETE"

backend:
  name: "claude"  # claude | gemini | codex

phases:
  - id: "phase-01"
    name: "Phase Name"
    prompt: "prompts/phase-01.md"
    max_iterations: 10
```

## Backends

| Backend | Command  | Default Flags                       | Prompt Mode |
|---------|----------|-------------------------------------|-------------|
| claude  | `claude` | `-p --dangerously-skip-permissions` | file        |
| gemini  | `gemini` | `--yolo`                            | stdin       |
| codex   | `codex`  | `--full-auto`                       | file        |

## Exit Codes

| Code | Meaning                              |
|------|--------------------------------------|
| 0    | Success (completion signal detected) |
| 1    | Max iterations/runtime reached       |
| 2    | Configuration error                  |
| 3    | Pre-flight check failed              |
| 4    | Too many consecutive errors          |
| 5    | Health check abort                   |
| 130  | Interrupted (SIGINT)                 |

## Architecture

```
ralph/
├── ports/              # Contracts (interfaces)
│   ├── backend.py      # BackendPort protocol
│   ├── config.py       # ConfigPort + types
│   ├── state.py        # StatePort protocol
│   ├── status.py       # HealthStatus, LoopStatus
│   └── errors.py       # Domain errors
├── adapters/           # Implementations
│   ├── backends/       # Claude, Gemini, Codex
│   ├── config/         # YAML loader (ACL)
│   ├── state/          # File state manager
│   └── cli/            # Typer application
└── app/                # Application layer
    ├── orchestrator.py  # Async orchestrator
    └── _mixin.py        # Shared orchestrator logic
```

## Documentation

| Document                                 | Description                          |
|------------------------------------------|--------------------------------------|
| [docs/usage.md](docs/usage.md)           | Complete user guide                  |
| [docs/architecture/](docs/architecture/) | Architecture Decision Records (ADRs) |
| [docs/conventions/](docs/conventions/)   | Development conventions              |
| [ROADMAP.md](ROADMAP.md)                 | Planned features and known issues    |
| [CONTRIBUTING.md](CONTRIBUTING.md)       | Contribution guidelines              |

## Development

```bash
make install          # Install dependencies
make qa               # Run all quality checks (lint + typecheck + test)
make qa/pre-push      # Full CI pipeline locally
make test             # Run all tests
make test/unit        # Unit tests only
make test/contract    # Contract tests
make test/smoke       # Smoke tests
make test/cov         # Tests with coverage
make lint             # Run ruff linter
make typecheck        # Run mypy (strict)
make format           # Format code
```

## Contributing

Contributions welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting PRs.

## License

MIT License - see [LICENSE](LICENSE) for details.

## Acknowledgments

Built with the assistance of Claude (Anthropic), Gemini (Google), and Codex (OpenAI).

## Credits

Based on the [Ralph Wiggum technique](https://ghuntley.com/ralph/) by Geoffrey Huntley.
