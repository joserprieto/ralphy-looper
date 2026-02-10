# ADR-018: Composition over Inheritance for Backend Architecture

**Status**: Accepted
**Date**: 2026-02-09
**Deciders**: Ralph Genesis Team
**Supersedes**: [ADR-009](ADR-009-backend-mixin-for-sync-async-code-reuse.md)

## Context

Since v0.4.0, Ralph's backend layer uses a class hierarchy:

```
_BackendMixin          (shared init, name, build_command)
  └── BaseBackend      (async execute, graceful kill)
        ├── ClaudeBackend   (_name="claude", _default_flags=..., stream-json overrides)
        ├── GeminiBackend   (_name="gemini", _default_flags=...)
        └── CodexBackend    (_name="codex", _default_flags=...)
```

Analysis of the actual subclass implementations reveals that **GeminiBackend and CodexBackend
contain zero behavioral overrides**. They only set four class-level configuration variables
(`_name`, `_default_command`, `_default_flags`, `_default_prompt_mode`). They are effectively
configuration records disguised as subclasses.

ClaudeBackend's only behavioral overrides (`build_command`, `_process_output_line`, `execute`)
were introduced in v0.7.0 exclusively for stream-json support — a concern orthogonal to
backend identity, addressed separately in [ADR-019](ADR-019-strategy-output-processing.md).

The entire inheritance hierarchy can be replaced by a single class parameterized via
constructor injection, following the Gang of Four principle: **"Favor object composition
over class inheritance"** (Design Patterns, 1994).

## Decision

### Eliminate the backend class hierarchy

Replace `ClaudeBackend`, `GeminiBackend`, `CodexBackend`, `_BackendMixin`, and `BaseBackend`
with a single **`SubprocessBackend`** class that receives its identity and behavior via
constructor parameters.

Backend differences become configuration data, not class identity:

```python
# Before: class identity
class ClaudeBackend(BaseBackend):
    _name = "claude"
    _default_command = "claude"
    _default_flags = ("-p", "--dangerously-skip-permissions")
    _default_prompt_mode = "file"

# After: constructor parameters
backend = SubprocessBackend(
    name="claude",
    command="claude",
    flags=("-p", "--dangerously-skip-permissions"),
    prompt_mode="file",
)
```

### Name: SubprocessBackend, not Backend

The name `SubprocessBackend` explicitly describes **what it does** (execute CLI tools via
`asyncio.create_subprocess_exec`), leaving room for future implementations of `BackendPort`
with genuinely different execution models (e.g., `ApiBackend` for direct HTTP/SDK integration).

### BackendPort remains unchanged

`BackendPort(Protocol)` in `ralph/ports/backend.py` is not modified. `SubprocessBackend`
satisfies the protocol via structural subtyping — no inheritance from the protocol is needed.
This relationship is itself the Strategy pattern at the architectural level: the Orchestrator
depends on the `BackendPort` contract, and the factory injects the concrete implementation.

### Factory maps names to configuration

```python
_BACKEND_CONFIGS: dict[str, dict[str, Any]] = {
    "claude": {
        "command": "claude",
        "flags": ("-p", "--dangerously-skip-permissions"),
        "prompt_mode": "stdin",  # stdin so Claude executes instructions (not analyzes a file)
    },
    "gemini": {
        "command": "gemini",
        "flags": ("--yolo",),
        "prompt_mode": "stdin",
    },
    "codex": {
        "command": "codex",
        "flags": ("--full-auto",),
        "prompt_mode": "file",
    },
}
```

## Alternatives Considered

| Alternative                                | Pros                                                         | Cons                                                                                  | Verdict      |
|--------------------------------------------|--------------------------------------------------------------|---------------------------------------------------------------------------------------|--------------|
| Keep class hierarchy (status quo)          | Familiar, matches existing code                              | Subclasses carry no behavior; inheritance without polymorphism is misleading           | Rejected     |
| Abstract Factory for backend creation      | Clear separation of creation from use                        | Over-engineered — a simple factory function suffices for configuration-only variation  | Rejected     |
| SubprocessBackend with config injection    | Single class, explicit dependencies, testable, composable    | Removes type-level identity (`isinstance` checks no longer possible)                  | **Accepted** |

## Consequences

### Positive

- Eliminates 4 files (`claude.py`, `gemini.py`, `codex.py`, `_mixin.py`) with zero behavioral loss
- Single class to maintain, test, and reason about for all subprocess-based backends
- Adding a new CLI backend requires zero new classes — only a configuration entry in the factory
- Consistent with the project's Hexagonal Architecture: `BackendPort` is the contract,
  `SubprocessBackend` is an adapter, and the relationship is structural (Protocol), not
  hierarchical (inheritance)
- Aligns with SOLID: Single Responsibility (subprocess lifecycle management),
  Open/Closed (extensible via composition, not inheritance), Dependency Inversion
  (depend on `BackendPort`, inject `SubprocessBackend`)

### Negative

- Loss of `isinstance(backend, ClaudeBackend)` type checks — mitigated by the `name` property
- Backend-specific behavior must use composition (Strategy injection) rather than subclass
  overrides — this is intentional but requires discipline
- ADR-009 is superseded; the `_BackendMixin` rationale (DRY across sync/async) is no longer
  applicable since v0.4.0 unified to async-only

### Neutral

- `BackendPort(Protocol)` is unchanged — no impact on the Orchestrator or other consumers
- The `SubprocessBackend` name communicates that future non-subprocess backends (API-based)
  would be separate implementations of `BackendPort`, not subclasses of `SubprocessBackend`

## References

- Gang of Four, *Design Patterns* (1994): "Favor object composition over class inheritance"
- [ADR-009](ADR-009-backend-mixin-for-sync-async-code-reuse.md) (superseded)
- [ADR-019](ADR-019-strategy-output-processing.md) (companion — Strategy for output processing)
- See also: [Backend diagrams](../diagrams/index.md#backends)
