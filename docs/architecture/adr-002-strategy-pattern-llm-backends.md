# ADR-002: Strategy Pattern for LLM Backends

**Status**: Accepted
**Date**: 2026-02-08
**Deciders**: Ralph Genesis Team

## Context

Ralph Orchestrator must support multiple AI coding assistant backends -- currently Claude CLI, Gemini CLI, and OpenAI
Codex CLI -- each with different executable names, command-line flags, and prompt-passing mechanisms (file argument vs.
stdin). The differences are significant:

| Backend | Command  | Default Flags                       | Prompt Mode             |
|---------|----------|-------------------------------------|-------------------------|
| Claude  | `claude` | `-p --dangerously-skip-permissions` | file (path as argument) |
| Gemini  | `gemini` | `--yolo`                            | stdin (piped input)     |
| Codex   | `codex`  | `--full-auto`                       | file (path as argument) |

The orchestrator core loop must execute any of these backends without being aware of their specific invocation details.
New backends may be added as the AI assistant ecosystem grows (e.g., a future API-based backend that does not use
subprocess execution at all). Users must also be able to override the default command, flags, and prompt mode for any
backend via configuration.

## Decision

We use the **Strategy Pattern** to implement backend interchangeability:

1. **`BackendPort` protocol** (`ralph/ports/backend.py`) defines the contract: `name` property,
   `build_command(prompt_file)` method, and `execute(prompt_file, timeout)` method returning `(output, exit_code)`.

2. **`BaseBackend` class** (`ralph/adapters/backends/base.py`) provides shared implementation for subprocess-based
   backends. It handles command construction, subprocess execution with timeout, stdin/file mode switching, and error
   handling (timeout returns exit code -1, command-not-found returns -2). Each concrete backend sets class-level
   attributes (`_name`, `_default_command`, `_default_flags`, `_default_prompt_mode`) and inherits all execution logic.

3. **Concrete backends** (`ClaudeBackend`, `GeminiBackend`, `CodexBackend`) are minimal classes (approximately 10 lines
   each) that only declare their default configuration values.

4. **`REGISTRY` dict** (`ralph/adapters/backends/__init__.py`) maps string names to backend classes:
   `{"claude": ClaudeBackend, "codex": CodexBackend, "gemini": GeminiBackend}`.

5. **`get_backend()` factory function** creates backend instances by name, accepting optional `command`, `flags`, and
   `prompt_mode` overrides that are forwarded to the constructor.

The orchestrator receives a `BackendPort` instance via constructor injection and calls `execute()` without knowing which
backend is active.

## Alternatives Considered

| Alternative                                            | Pros                                                                                                                                                                                                                                                       | Cons                                                                                                                                                                                                                                                                                | Verdict                                                                                                               |
|--------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------|
| **Strategy Pattern with Protocol + Registry (chosen)** | Clean separation of concerns; adding a backend is a single file + one registry entry; shared behavior in `BaseBackend` avoids duplication; factory function centralizes instantiation with override support; the orchestrator only depends on the protocol | Requires understanding the pattern; registry must be kept in sync with implementations; the `BaseBackend` assumes subprocess-based execution, which may not fit all future backends                                                                                                 | **Selected**                                                                                                          |
| If/else chain in the orchestrator                      | Simple to implement initially; all backend logic is in one place; easy to read linearly                                                                                                                                                                    | Violates Open/Closed Principle; every new backend modifies the orchestrator; the chain grows linearly; no way to test a single backend in isolation; cannot override command/flags cleanly                                                                                          | Rejected: does not scale and couples the core to infrastructure                                                       |
| Plugin system (entry points / dynamic loading)         | Maximum extensibility; third-party backends can register without modifying Ralph code; follows setuptools conventions                                                                                                                                      | Heavy machinery for three backends; dynamic loading introduces debugging complexity; plugin discovery adds startup latency; version compatibility between plugins and core is hard to manage                                                                                        | Rejected: over-engineered for current backend count; can be introduced later if community-contributed backends emerge |
| Abstract Base Class (ABC)                              | Explicit contract enforcement via `abstractmethod`; IDE support for "implement all methods"; familiar OOP pattern                                                                                                                                          | Forces nominal subtyping (backends must inherit from the ABC); less Pythonic than structural typing via Protocol; multiple inheritance issues if backends also inherit from `BaseBackend`; the ABC would need to live in the ports layer, coupling it to a concrete class hierarchy | Rejected: Protocol is more idiomatic and flexible in Python 3.11+                                                     |

## Consequences

### Positive

- Adding a new subprocess-based backend requires only: (a) a class inheriting `BaseBackend` with four class
  attributes, (b) one line added to `REGISTRY`. Zero changes to the orchestrator or any existing backend.
- Each backend can be unit-tested independently by constructing it directly with overridden command/flags.
- The `get_backend()` factory transparently supports user configuration overrides (custom command path, custom flags,
  prompt mode switching).
- The `BaseBackend` shared implementation ensures consistent error handling (timeout, command-not-found) across all
  subprocess-based backends.

### Negative

- A future backend that does not use subprocess execution (e.g., a direct API client) cannot extend `BaseBackend` and
  must implement the `BackendPort` protocol from scratch. This is acceptable but means `BaseBackend` is not truly
  universal.
- The `REGISTRY` dictionary is manually maintained. If a developer creates a backend class but forgets to register it,
  it will not be discoverable via `get_backend()`.

### Neutral

- The `BackendPort` protocol uses structural subtyping, so any object with the right methods satisfies it regardless of
  class hierarchy. This means `BaseBackend` subclasses satisfy `BackendPort` implicitly without a direct inheritance
  relationship to the protocol.
- Backend selection is determined at startup (via configuration) and cannot change during a running orchestration loop.
  This is by design -- mid-loop backend switching would complicate state management.

## References

- [ralph/ports/backend.py](../../ralph/ports/backend.py) -- `BackendPort` protocol with `name`, `build_command()`, and
  `execute()` contract
- [ralph/adapters/backends/__init__.py](../../ralph/adapters/backends/__init__.py) -- `REGISTRY` dict and
  `get_backend()` factory function
- [ralph/adapters/backends/base.py](../../ralph/adapters/backends/base.py) -- `BaseBackend` shared implementation with
  subprocess execution
- [ralph/adapters/backends/claude.py](../../ralph/adapters/backends/claude.py) -- `ClaudeBackend` (command=claude,
  flags=-p --dangerously-skip-permissions, mode=file)
- [ralph/adapters/backends/gemini.py](../../ralph/adapters/backends/gemini.py) -- `GeminiBackend` (command=gemini,
  flags=--yolo, mode=stdin)
- [ralph/adapters/backends/codex.py](../../ralph/adapters/backends/codex.py) -- `CodexBackend` (command=codex,
  flags=--full-auto, mode=file)
- [ralph/app/orchestrator.py](../../ralph/app/orchestrator.py) -- Orchestrator consuming `BackendPort` via constructor
  injection
