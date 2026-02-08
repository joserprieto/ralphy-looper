# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.3.0] - 2026-02-08

### Added

- Hexagonal architecture with ports and adapters
- Multiple backend support: Claude, Gemini, Codex (Strategy pattern)
- CLI with Typer: `run`, `init`, `version` commands
- YAML configuration with ACL pattern
- File-based state persistence with atomic writes
- Signal-based completion detection (LOOP_COMPLETE, PHASE_COMPLETE)
- Multi-phase sequential execution
- Iteration logging with timestamps
- Pre-flight checks (Python version, backend availability, file existence)
- Callback-based UI integration (Dependency Inversion)
- Full type safety with mypy strict mode
- 43 tests (unit + integration)
- Project scaffolding via `ralph init`

[0.3.0]: https://github.com/joserprieto/ralph-orchestrator/releases/tag/v0.3.0
