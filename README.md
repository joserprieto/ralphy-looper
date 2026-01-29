# Ralph Orchestrator

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Full-featured Python orchestrator for AI coding loops with hexagonal architecture.

## Features

- **Hexagonal Architecture** - Clean separation of ports and adapters
- **Multiple Backends** - Claude, Gemini, Codex (Strategy pattern)
- **Type Safety** - Full type hints with Python 3.11+
- **CLI** - Typer-based with rich output
- **Testable** - 43 tests (unit + integration)
- **Scaffolding** - `ralph init` creates project structure

## Installation

```bash
cd tools/ralph-orchestrator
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

| Backend | Command | Default Flags | Prompt Mode |
|---------|---------|---------------|-------------|
| claude | `claude` | `-p --dangerously-skip-permissions` | file |
| gemini | `gemini` | `--yolo` | stdin |
| codex | `codex` | `--full-auto` | file |

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success (completion signal detected) |
| 1 | Max iterations/runtime reached |
| 2 | Configuration error |
| 3 | Pre-flight check failed |
| 4 | Too many consecutive errors |
| 130 | Interrupted (SIGINT) |

## Architecture

```
ralph/
├── ports/           # Contracts (interfaces)
│   ├── backend.py   # BackendPort protocol
│   ├── config.py    # ConfigPort + types
│   └── state.py     # StatePort protocol
├── adapters/        # Implementations
│   ├── backends/    # Claude, Gemini, Codex
│   ├── config/      # YAML loader (ACL)
│   └── cli/         # Typer application
└── app/             # Application layer
    ├── orchestrator.py
    └── state.py
```

## Documentation

| Document | Description |
|----------|-------------|
| [ROADMAP.md](ROADMAP.md) | Planned features and known issues |
| [docs/claude-usage-api.md](docs/claude-usage-api.md) | Claude subscription usage API |
| [docs/multi-account.md](docs/multi-account.md) | Multi-account configuration |

## Development

```bash
# Run tests
poetry run pytest -v

# Run with coverage
poetry run pytest --cov=ralph

# Type checking
poetry run mypy ralph/
```

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting PRs.

## License

MIT License - see [LICENSE](LICENSE) for details.

## Credits

Based on the [Ralph Wiggum technique](https://ghuntley.com/ralph/) by Geoffrey Huntley.
