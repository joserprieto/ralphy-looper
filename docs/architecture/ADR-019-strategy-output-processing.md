# ADR-019: Strategy Pattern for Output Line Processing

**Status**: Accepted
**Date**: 2026-02-09
**Deciders**: Ralph Genesis Team
**Amends**: [ADR-017](ADR-017-stream-json-output.md)

## Context

ADR-017 introduced a `_process_output_line(raw_line: str) -> str` hook in `BaseBackend` using
the Template Method pattern. The default implementation returns the raw line unchanged (identity),
and `ClaudeBackend` overrides it to parse NDJSON events when `output_format == "stream-json"`.

Analysis of this design reveals three problems:

1. **Speculative Generality**: Only `ClaudeBackend` overrides the hook. `GeminiBackend` and
   `CodexBackend` inherit the identity implementation without modification. A Template Method
   with a single override is an abstraction without justification.

2. **Conditional logic inside the override**: `ClaudeBackend._process_output_line()` contains
   `if self._output_format != "stream-json": return raw_line` — the override sometimes acts
   as the base implementation. This is a code smell: the override doesn't always override.

3. **Violated Single Responsibility**: Output line processing (parsing NDJSON, accumulating
   token metadata, extracting text deltas) is a concern **orthogonal to backend identity**.
   Claude can process output as plain text or as stream-json. This variation occurs along
   a different axis than "which CLI tool to run", yet the Template Method couples both
   concerns into the same class hierarchy.

With [ADR-018](ADR-018-composition-over-inheritance-backends.md) eliminating the class
hierarchy entirely, the Template Method pattern loses its host — there are no subclasses
to override it.

## Decision

### Replace Template Method with injected Strategy

Remove `_process_output_line()` from `SubprocessBackend`. Instead, accept an optional
line processor via constructor injection:

```python
class SubprocessBackend:
    def __init__(
        self,
        *,
        name: str,
        command: str,
        flags: tuple[str, ...],
        prompt_mode: str,
        line_processor: ClaudeStreamProcessor | None = None,
    ) -> None:
        ...
```

The `execute()` method delegates to the processor when present:

```python
async for raw_line in process.stdout:
    line = raw_line.decode(errors="replace")
    display = self._line_processor.process_line(line) if self._line_processor else line
```

### Concrete Strategy, no Port — Fowler's "Three Strikes"

`ClaudeStreamProcessor` is a **concrete class** in `ralph/adapters/backends/`, not an
implementation of a generic `OutputProcessorPort` in `ralph/ports/`.

This follows Martin Fowler's principle: **"Three strikes and you refactor"** (*Refactoring*,
1999). With N=1 (only Claude has structured streaming today), creating a generic contract
risks designing a wrong abstraction informed by a single example. The contract would
inevitably be shaped by Claude CLI's NDJSON protocol, producing a leaky abstraction that
may not fit future backends (e.g., Gemini's SSE format, Codex's potential binary protocol).

**When N=2 arrives** (a second backend with structured output), the generic
`OutputProcessorPort` should be extracted to `ralph/ports/`, informed by two real
implementations that reveal the true shape of the abstraction.

### ClaudeStreamProcessor responsibilities

The Strategy encapsulates all stream-json concerns in one place:

- `process_line(raw_line: str) -> str` — Parse NDJSON, return display text (or empty to skip)
- `extra_flags() -> tuple[str, ...]` — Return CLI flags needed (`--output-format stream-json --verbose`)
- `reset() -> None` — Clear accumulated state before each execution
- `execution_metadata: ExecutionMetadata | None` — Aggregated metadata from the last run

### Metadata access

`SubprocessBackend` exposes `execution_metadata` as a property that delegates to the
processor. The Orchestrator accesses it without knowing the processor exists:

```python
metadata = getattr(self._backend, 'execution_metadata', None)
```

This preserves `BackendPort` protocol compatibility — backends without a processor
simply return `None`.

### Why Strategy over Decorator

A Decorator pattern was considered but rejected because the processing must occur **inside**
the stdout read loop of `execute()` — at the point where each line is decoded. A Decorator
wraps `execute()` from outside, creating structural problems:

- The inner `execute()` accumulates raw NDJSON in its return value; the Decorator must
  discard and reconstruct the output
- Signal detection (e.g., `PHASE_COMPLETE`) operates on the return value and would fail
  on raw NDJSON
- stderr handling and 10MB truncation logic would be duplicated

Strategy operates at the right level of abstraction: per-line transformation inside the
existing execution flow.

## Alternatives Considered

| Alternative                               | Pros                                           | Cons                                                                                    | Verdict      |
|-------------------------------------------|-------------------------------------------------|-----------------------------------------------------------------------------------------|--------------|
| Template Method (ADR-017, status quo)     | Simple, one method                              | Speculative generality, conditional in override, couples concerns to class hierarchy    | Rejected     |
| Decorator wrapping BackendPort            | Doesn't modify SubprocessBackend                | Structural mismatch with internal I/O loop; corrupts return value; duplicates logic     | Rejected     |
| Generic OutputProcessorPort in ports/     | Maximum extensibility                           | Wrong abstraction at N=1 (Fowler's Three Strikes); leaky abstraction risk               | Deferred     |
| Concrete Strategy injected (chosen)       | SRP, testable, composable, no premature abstraction | Slightly more wiring in factory; no compile-time contract enforcement                 | **Accepted** |

## Consequences

### Positive

- **SRP**: Subprocess lifecycle management and output parsing are separate classes
- **Testability**: `ClaudeStreamProcessor` is independently testable without instantiating
  a backend or subprocess
- **No conditional logic**: The factory decides whether to inject a processor; no mode
  checks inside the processing code
- **Composition over Inheritance**: Behavior varies by injecting different objects, not by
  subclassing
- **DI explicit**: The dependency is visible in the constructor signature

### Negative

- No compile-time contract enforcement for new processors until `OutputProcessorPort` is
  extracted (deferred to N=2)
- Factory must know which processor to create for which backend+format combination
- `execution_metadata` is exposed via duck typing (`getattr`), not via `BackendPort` protocol

### Neutral

- The Strategy pattern is already the architectural pattern of the project (ports = Strategy
  interfaces, adapters = Strategy implementations). This ADR applies the same principle at
  a lower level of granularity.

## References

- Martin Fowler, *Refactoring* (1999): "Three strikes and you refactor"
- Gang of Four, *Design Patterns* (1994): Strategy pattern
- [ADR-017](ADR-017-stream-json-output.md) (amended — Template Method replaced by Strategy)
- [ADR-018](ADR-018-composition-over-inheritance-backends.md) (companion — hierarchy elimination)
- [ADR-020](ADR-020-stream-events-adapters-layer.md) (companion — layer boundary correction)
- See also: [Backend diagrams](../diagrams/index.md#backends)
