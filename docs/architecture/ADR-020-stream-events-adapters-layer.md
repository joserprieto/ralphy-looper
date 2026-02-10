# ADR-020: Stream Event Types in Adapters Layer

**Status**: Accepted
**Date**: 2026-02-09
**Deciders**: Ralph Genesis Team
**Amends**: [ADR-017](ADR-017-stream-json-output.md)

## Context

ADR-017 placed all stream event types and the parsing function in `ralph/ports/stream_events.py`:

- `StreamEvent`, `SystemInitEvent`, `TextDeltaEvent`, `AssistantMessageEvent`, `ResultEvent`
  (frozen dataclasses)
- `ExecutionMetadata` (frozen dataclass)
- `parse_stream_line()` (pure function)

In Ralph's Hexagonal Architecture, `ralph/ports/` contains **domain contracts** (`Protocol`
classes) and **domain value objects** that are genuinely backend-agnostic. Examples:

| File | Contents | Backend-agnostic? |
|------|----------|--------------------|
| `backend.py` | `BackendPort(Protocol)` | Yes — any backend |
| `config.py` | `OrchestratorConfig` | Yes — generic config |
| `verification.py` | `VerificationResult` | Yes — any verifier |
| `stream_events.py` | `TextDeltaEvent`, `parse_stream_line()`, ... | **No — Claude CLI specific** |

The stream event types map 1:1 to Claude CLI's NDJSON protocol:

- `"type": "system"` with `"subtype": "init"` → `SystemInitEvent`
- `"type": "stream_event"` with `"delta.type": "text_delta"` → `TextDeltaEvent`
- `"type": "assistant"` → `AssistantMessageEvent`
- `"type": "result"` → `ResultEvent`

These are **transport-layer types specific to a single adapter**, not domain concepts.
`parse_stream_line()` contains parsing logic that knows about Claude CLI's JSON schema.
Placing these in `ralph/ports/` violates the hexagonal layer boundary — infrastructure
details leak into the domain.

**However**, `ExecutionMetadata` IS a domain concept. Any backend could report execution
metadata: model used, tokens consumed, cost, duration, tools invoked. It is genuinely
backend-agnostic.

Following Fowler's **"Three strikes and you refactor"** principle: with N=1 (only Claude
produces structured metadata today), we keep `ExecutionMetadata` as a concrete value object
in ports without creating a generic `StreamEventPort`. When a second backend produces
structured metadata, the abstraction will be informed by two real examples.

## Decision

### Move Claude-specific types to adapters layer

Relocate the following from `ralph/ports/stream_events.py` to
`ralph/adapters/backends/claude_stream.py`:

- `StreamEvent` (base dataclass)
- `SystemInitEvent`
- `TextDeltaEvent`
- `AssistantMessageEvent`
- `ResultEvent`
- `parse_stream_line()` and its private helpers

These types are consumed exclusively by `ClaudeStreamProcessor`
([ADR-019](ADR-019-strategy-output-processing.md)), which also lives in the adapters layer.
The import chain stays within a single layer: no cross-layer leakage.

### Keep ExecutionMetadata in ports

`ExecutionMetadata` remains in `ralph/ports/` (either in `config.py` alongside
`OrchestratorConfig`, or in a dedicated `ralph/ports/execution.py`). It is referenced by:

- `ClaudeStreamProcessor` (adapters) — produces it
- `format_log_content()` (ports/logging) — formats it for iteration logs
- `Orchestrator` (app) — passes it from backend to logger

This cross-layer usage confirms it is a **domain value object**, not adapter infrastructure.

### No generic StreamEventPort

Following Fowler's three strikes principle, no generic contract for stream events is created.
The Claude-specific types are sufficient for N=1. If a second backend introduces structured
streaming (e.g., Gemini SSE events), the generic abstraction should be designed with both
formats informing its shape — not pre-designed from Claude's format alone.

## Alternatives Considered

| Alternative                                    | Pros                                      | Cons                                                                              | Verdict      |
|------------------------------------------------|-------------------------------------------|-----------------------------------------------------------------------------------|--------------|
| Keep everything in ports/ (ADR-017 status quo) | No file moves needed                      | Claude-specific types in domain layer violate hexagonal boundaries                | Rejected     |
| Generic StreamEventPort in ports/              | Maximum future-proofing                   | Wrong abstraction at N=1; leaky abstraction shaped by Claude's protocol           | Deferred     |
| Move everything to adapters/ including metadata | Complete separation                      | `ExecutionMetadata` IS domain; used by Orchestrator and log formatting            | Rejected     |
| Split: metadata in ports, events in adapters   | Correct layer boundaries; domain-pure ports | Requires moving files; one more import path to track                            | **Accepted** |

## Consequences

### Positive

- `ralph/ports/` contains only domain contracts and backend-agnostic value objects
- Claude CLI protocol details are encapsulated in the adapters layer where they belong
- `ExecutionMetadata` is correctly positioned as a domain concept available to all layers
- Clear ownership: `ClaudeStreamProcessor` owns its event types and parser

### Negative

- File relocation required (one-time migration cost)
- Tests referencing `ralph.ports.stream_events` must update imports

### Neutral

- `ralph/ports/stream_events.py` is deleted; no empty module remains
- Smoke tests for stream event imports will point to the new location
- When N=2 arrives and a generic port is extracted, `ExecutionMetadata` is already
  correctly positioned in ports — only the event types need a new abstraction

## References

- Martin Fowler, *Refactoring* (1999): "Three strikes and you refactor"
- Alistair Cockburn, *Hexagonal Architecture* (2005): ports as domain contracts
- [ADR-017](ADR-017-stream-json-output.md) (amended — types relocated)
- [ADR-019](ADR-019-strategy-output-processing.md) (companion — Strategy consumes these types)
- See also: [Backend diagrams](../diagrams/index.md#backends)
