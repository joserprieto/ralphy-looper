# Changelog

All notable changes to **ralph-orchestrator** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [0.4.2](https://github.com/joserprieto/ralph-orchestrator/compare/v0.4.1...v0.4.2) (2026-02-09)

### Features

* hardening, polish, and CI improvements (H1-H8) ([0439d5e]())

## [0.4.1](https://github.com/joserprieto/ralph-orchestrator/compare/v0.4.0...v0.4.1) (2026-02-09)

### Bug Fixes

* exclude .semver from end-of-file-fixer hook ([f522f84](https://github.com/joserprieto/ralph-orchestrator/commit/f522f84))
* security, correctness, and DX improvements (C1-C10) ([745c9b0](https://github.com/joserprieto/ralph-orchestrator/commit/745c9b0))

### Documentation

* document .semver exclusion from end-of-file-fixer hook ([abbf631](https://github.com/joserprieto/ralph-orchestrator/commit/abbf631))

## [0.4.0](https://github.com/joserprieto/ralph-orchestrator/compare/v0.3.0...v0.4.0) (2026-02-09)

### Features

* async-only unification, resilience features, E2E tests ([43aeefc](https://github.com/joserprieto/ralph-orchestrator/commit/43aeefc))
* post-review remediation — async evolution, atomic state, Faker mothers ([ecab896](https://github.com/joserprieto/ralph-orchestrator/commit/ecab896))

### Documentation

* add subagent support documentation and roadmap ([bf24bb0](https://github.com/joserprieto/ralph-orchestrator/commit/bf24bb0))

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
