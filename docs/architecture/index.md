# Architecture Decision Records (ADRs)

This directory contains Architecture Decision Records for the Ralph Orchestrator project. ADRs document significant
architectural decisions, their context, the alternatives considered, and their consequences.

## ADR Index

| ADR                                                     | Title                                                | Status   | Date       |
|---------------------------------------------------------|------------------------------------------------------|----------|------------|
| [ADR-001](adr-001-hexagonal-architecture.md)            | Hexagonal Architecture (Ports & Adapters)            | Accepted | 2026-02-08 |
| [ADR-002](adr-002-strategy-pattern-llm-backends.md)     | Strategy Pattern for LLM Backends                    | Accepted | 2026-02-08 |
| [ADR-003](adr-003-file-based-state-persistence.md)      | File-based State Persistence with Atomic Writes      | Accepted | 2026-02-08 |
| [ADR-004](adr-004-yaml-anti-corruption-layer.md)        | Anti-Corruption Layer for Configuration (YAML ACL)   | Accepted | 2026-02-08 |
| [ADR-005](adr-005-signal-based-completion-detection.md) | Signal-based Phase/Loop Completion Detection         | Accepted | 2026-02-08 |
| [ADR-006](adr-006-callback-based-ui-integration.md)     | Callback-based UI Integration (Dependency Inversion) | Accepted | 2026-02-08 |
| ADR-007                                                 | *(reserved)*                                         | -        | -          |
| ADR-008                                                 | *(reserved)*                                         | -        | -          |
| ADR-009                                                 | *(reserved)*                                         | -        | -          |
| ADR-010                                                 | *(reserved)*                                         | -        | -          |
| ADR-011                                                 | *(reserved)*                                         | -        | -          |
| ADR-012                                                 | *(reserved)*                                         | -        | -          |
| ADR-013                                                 | *(reserved)*                                         | -        | -          |
| [ADR-014](adr-014-testing-strategy.md)                  | Testing Strategy — Deterministic E2E with Mock Backends | Accepted | 2026-02-08 |
| [ADR-015](ADR-015-output-streaming.md)                  | Real-Time Output Streaming via Async Pipe Tee           | Accepted | 2026-02-09 |
| [ADR-016](ADR-016-phase-verification-agents.md)         | Phase Verification Agents — Multi-Agent Consensus       | Proposed | 2026-02-09 |

## How to Use

- **New decisions**: Copy [adr-template.md](adr-template.md) and fill in the sections.
- **Numbering**: Use sequential three-digit numbers (e.g., ADR-007).
- **Status lifecycle**: `Proposed` --> `Accepted` --> `Deprecated` / `Superseded`.
- **Retroactive ADRs**: ADR-001 through ADR-006 were written retroactively to document decisions already implemented in
  the codebase.

## Conventions

- One ADR per file, named `adr-NNN-short-title.md`.
- Keep ADRs immutable once accepted. If a decision changes, create a new ADR that supersedes the old one.
- Include references to the actual source files that implement the decision.
- The "Alternatives Considered" table must include at least two alternatives plus the chosen approach.
