# ADR-001: Hexagonal Architecture (Ports & Adapters)

**Status**: Accepted
**Date**: 2026-02-08
**Deciders**: Ralph Genesis Team

## Context

Ralph Orchestrator needs a clean separation between business logic (the orchestration loop, state transitions, phase
management) and infrastructure concerns (which LLM backend to call, how to persist state, how to load configuration, how
to render CLI output). Without this separation, the orchestrator would be tightly coupled to specific tools, making it
difficult to:

- Swap LLM backends (Claude, Gemini, Codex) without modifying core logic.
- Test the orchestration loop in isolation without real subprocess calls.
- Change persistence strategies (files, databases) without touching business rules.
- Add new UI surfaces (TUI, web dashboard) without rewriting the orchestrator.

The project is a developer tool that must remain extensible as the AI coding assistant ecosystem rapidly evolves. New
backends, configuration formats, and deployment targets are expected.

## Decision

We use **Hexagonal Architecture (Ports & Adapters)**, organizing the codebase into three distinct layers:

- **`ralph/ports/`** -- Contracts (Python `Protocol` classes) that define how the application layer interacts with the
  outside world. Ports are pure interfaces with no implementation logic. The three ports are `BackendPort`, `StatePort`,
  and `ConfigPort`.
- **`ralph/adapters/`** -- Concrete implementations of the port contracts. Adapters handle all infrastructure concerns:
  `backends/` (Claude, Gemini, Codex subprocess execution), `config/` (YAML loading and translation), and `cli/` (
  Typer-based CLI with Rich output).
- **`ralph/app/`** -- The application core containing business logic. The `Orchestrator` class depends exclusively on
  port protocols, never on concrete adapters. The `FileStateManager` lives in `app/` as a thin state wrapper but
  conforms to `StatePort`.

Dependencies flow inward: adapters depend on ports, the app layer depends on ports, but ports depend on nothing.
Adapters are injected into the app layer via constructor injection in the CLI entry point (`typer_app.py`).

## Alternatives Considered

| Alternative                                          | Pros                                                                                                                                                                           | Cons                                                                                                                                                                                                                     | Verdict                                                              |
|------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------|
| **Hexagonal Architecture (chosen)**                  | Clear dependency direction; ports are explicit contracts; easy to test core in isolation; adapters are independently replaceable; natural fit for strategy pattern on backends | Requires more files and indirection than simpler approaches; developers must understand the pattern; overkill for trivially simple apps                                                                                  | **Selected**                                                         |
| Layered Architecture (Controller-Service-Repository) | Familiar to most developers; well-understood layer boundaries                                                                                                                  | Layers tend to leak; difficult to swap horizontal concerns (e.g., two backends at the same layer); dependency direction is top-down only, making the core depend on infrastructure interfaces defined lower in the stack | Rejected: does not cleanly support multiple interchangeable backends |
| Clean Architecture (full Uncle Bob)                  | Very rigorous separation; use-case-driven design; entities, use cases, interface adapters, frameworks as concentric rings                                                      | Excessive ceremony for a CLI tool of this size; requires many more layers (entities, use cases, presenters, gateways); the orchestrator has only one primary use case (run loop)                                         | Rejected: over-engineered for current scope                          |
| No explicit architecture (flat modules)              | Fastest to prototype; minimal boilerplate; easy for a single developer to hold in their head                                                                                   | Becomes unmaintainable as backend count grows; testing requires mocking internals; no clear extension points; configuration and business logic intertwine                                                                | Rejected: does not support the extensibility requirements            |

## Consequences

### Positive

- The `Orchestrator` class can be fully unit-tested by injecting mock implementations of `BackendPort` and `StatePort`,
  with no subprocess calls or file I/O.
- Adding a new LLM backend (e.g., a future Anthropic API backend) requires only creating a new adapter class and
  registering it -- zero changes to the core loop.
- Configuration format can change from YAML to TOML or JSON by writing a new `ConfigPort` adapter, without touching the
  orchestrator.
- The port protocols serve as living documentation of the system's integration boundaries.

### Negative

- New contributors must understand the hexagonal pattern to navigate the codebase effectively.
- Simple changes (e.g., adding a field to backend configuration) may touch multiple files across layers (port
  definition, adapter implementation, config translation).
- The indirection through protocols adds a small cognitive overhead when tracing execution flow.

### Neutral

- The project uses Python `Protocol` (structural subtyping) rather than abstract base classes, so adapters do not need
  to explicitly inherit from port classes. This is idiomatic Python but may surprise developers from languages with
  nominal typing.
- The `FileStateManager` implementation resides in `ralph/app/state.py` rather than `ralph/adapters/` because it is the
  only state implementation currently. It could be relocated if multiple state backends are introduced.

## References

- [ralph/ports/**init**.py](../../ralph/ports/__init__.py) -- Port layer package exporting all contracts
- [ralph/ports/backend.py](../../ralph/ports/backend.py) -- `BackendPort` protocol definition
- [ralph/ports/config.py](../../ralph/ports/config.py) -- `ConfigPort` protocol and config dataclasses
- [ralph/ports/state.py](../../ralph/ports/state.py) -- `StatePort` protocol and `LoopState` dataclass
- [ralph/adapters/backends/](../../ralph/adapters/backends/) -- Backend adapter implementations
- [ralph/adapters/config/yaml_loader.py](../../ralph/adapters/config/yaml_loader.py) -- YAML configuration adapter
- [ralph/adapters/cli/typer_app.py](../../ralph/adapters/cli/typer_app.py) -- CLI adapter and dependency wiring
- [ralph/app/orchestrator.py](../../ralph/app/orchestrator.py) -- Core orchestration logic (depends only on ports)
- [ralph/app/state.py](../../ralph/app/state.py) -- File-based state manager
