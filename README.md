# Ralph Orchestrator

[![CI](https://github.com/joserprieto/ralph-orchestrator/actions/workflows/ci.yml/badge.svg)](https://github.com/joserprieto/ralph-orchestrator/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Typed](https://img.shields.io/badge/typing-strict-green.svg)](https://mypy-lang.org/)

**Run AI coding assistants in automated loops with crash recovery, health monitoring, and multi-phase orchestration.**

Ralph solves the problem of manually babysitting AI coding sessions. Instead of watching Claude, Gemini, or Codex work and restarting them when they stall, Ralph runs them in a loop — detecting completion signals, handling errors with exponential backoff, and persisting state so you can resume after interruptions.

### Who is this for?

- Developers using the [Ralph Wiggum technique](https://ghuntley.com/ralph/) for AI-assisted coding
- Teams running long-running AI coding sessions that need supervision
- Anyone who wants to automate multi-phase AI workflows with different prompts

### Quick example

```bash
# Scaffold a project
ralph init my-project && cd my-project

# Edit your prompt, then run
ralph run ralph.yaml
```

```
============================================================
  Ralph Loop - Main Phase
============================================================

Backend: claude
Prompt: prompts/phase-01-main.md
Max iterations: 30

>>> Iteration 1 [phase-01]
>>> Iteration 2 [phase-01]
Completed: phase-01

Loop completed successfully
```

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

# Check state
ralph status ralph.yaml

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

---

<details>
<summary><strong>Architecture</strong></summary>

Ralph follows **Hexagonal Architecture** (Ports & Adapters):

```
ralph/
├── ports/              # Contracts (interfaces)
│   ├── backend.py      # BackendPort protocol
│   ├── config.py       # ConfigPort + types
│   ├── state.py        # StatePort protocol
│   ├── logging.py      # IterationLogPort protocol
│   ├── status.py       # HealthStatus, LoopStatus
│   └── errors.py       # Domain errors
├── adapters/           # Implementations
│   ├── backends/       # Claude, Gemini, Codex
│   ├── config/         # YAML loader (ACL)
│   ├── state/          # File state manager
│   ├── logging/        # File iteration logger
│   └── cli/            # Typer application
└── app/                # Application layer
    ├── orchestrator.py  # Async orchestrator
    └── _mixin.py        # Shared orchestrator logic
```

</details>

<details>
<summary><strong>Documentation</strong></summary>

| Document                                 | Description                          |
|------------------------------------------|--------------------------------------|
| [docs/usage.md](docs/usage.md)           | Complete user guide                  |
| [docs/architecture/](docs/architecture/) | Architecture Decision Records (ADRs) |
| [docs/conventions/](docs/conventions/)   | Development conventions              |
| [ROADMAP.md](ROADMAP.md)                 | Planned features and known issues    |
| [CONTRIBUTING.md](CONTRIBUTING.md)       | Contribution guidelines              |

</details>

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
