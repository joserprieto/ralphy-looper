# ADR-006: Callback-based UI Integration (Dependency Inversion)

**Status**: Accepted
**Date**: 2026-02-08
**Deciders**: Ralph Genesis Team

## Context

The `Orchestrator` class needs to report progress to the user during execution: when an iteration starts, when it ends (
with timing and exit code), and when a phase completes. However, the orchestrator lives in the application layer (
`ralph/app/`) and must not depend on any specific UI framework. The current UI uses Rich console output via Typer, but
future requirements may include:

- A TUI (terminal user interface) with live-updating panels.
- A web dashboard for remote monitoring.
- A JSON-lines output mode for machine consumption.
- A silent mode for CI/CD pipelines.
- Integration with notification systems (Slack, email) on phase completion.

If the orchestrator directly imported and called `rich.console.Console`, it would violate the hexagonal architecture
boundary (ADR-001) and make it impossible to swap or disable UI output without modifying the core loop.

## Decision

We use **optional callbacks injected via constructor** to achieve dependency inversion for UI integration:

1. **Three callback hooks** are defined as optional parameters in the `Orchestrator.__init__()`:

   ```python
   def __init__(
       self,
       config: OrchestratorConfig,
       backend: BackendPort,
       state_manager: StatePort,
       *,
       on_iteration_start: Callable[[int, int, PhaseConfig], None] | None = None,
       on_iteration_end: Callable[[IterationResult], None] | None = None,
       on_phase_complete: Callable[[PhaseConfig], None] | None = None,
   ) -> None:
   ```

2. **Callback signatures** are typed with `Callable` from `collections.abc`:
    - `on_iteration_start(iteration: int, max_iter: int, phase: PhaseConfig)` -- called before each backend execution.
    - `on_iteration_end(result: IterationResult)` -- called after each backend execution with the full result (output,
      exit code, duration, detected signals, log path).
    - `on_phase_complete(phase: PhaseConfig)` -- called when a phase finishes via `PHASE_COMPLETE` signal.

3. **Null-safe invocation**: The orchestrator checks `if self._on_iteration_start:` before calling, so passing `None` (
   the default) silently disables all UI output. This enables silent/headless execution with zero configuration.

4. **CLI adapter wires callbacks**: In `ralph/adapters/cli/typer_app.py`, three module-level functions (
   `on_iteration_start`, `on_iteration_end`, `on_phase_complete`) use Rich console to format and display progress. These
   are passed to the `Orchestrator` constructor during the `run` command setup.

## Alternatives Considered

| Alternative                                     | Pros                                                                                                                                                                                                                                                                                                  | Cons                                                                                                                                                                                                                                                               | Verdict                                                                             |
|-------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------|
| **Optional callbacks via constructor (chosen)** | Minimal interface; no new classes or protocols needed; `None` default enables silent mode naturally; callbacks are simple functions, easy to test and compose; follows dependency inversion without introducing framework; typed signatures provide IDE support; the orchestrator has zero UI imports | Limited to fire-and-forget notifications (callbacks cannot influence orchestrator behavior); no built-in way to aggregate events; callback registration is all-or-nothing per hook point; adding a new hook requires modifying the constructor signature           | **Selected**                                                                        |
| Observer pattern (publish/subscribe)            | Supports multiple listeners per event; listeners can be added/removed dynamically; decouples publisher from subscriber count                                                                                                                                                                          | Requires an event system infrastructure (event classes, dispatcher, subscription management); over-engineered for three event types and one subscriber; debugging event flow is harder than following direct function calls; implicit coupling through event names | Rejected: excessive infrastructure for the current number of events and subscribers |
| Event bus / message broker                      | Maximum decoupling; supports async consumers; events can be persisted or replayed; natural fit for distributed systems                                                                                                                                                                                | Massive over-engineering for a single-process CLI tool; introduces complexity for event ordering, error handling in consumers, and bus lifecycle management; external dependency or significant custom code                                                        | Rejected: inappropriate for a local CLI application                                 |
| Direct Rich console dependency in orchestrator  | Simplest implementation; no indirection; output formatting is co-located with the logic that generates events                                                                                                                                                                                         | Violates hexagonal architecture; orchestrator cannot be used without Rich installed; testing requires mocking Rich console; cannot switch to a different UI framework without modifying core logic; prevents headless/silent operation                             | Rejected: creates a hard dependency from application core to infrastructure         |

## Consequences

### Positive

- The `Orchestrator` class has zero imports from UI libraries (no `rich`, no `typer`, no `click`). It can be
  instantiated and tested with `on_iteration_start=None, on_iteration_end=None, on_phase_complete=None` for completely
  silent execution.
- The callback approach requires no new classes, protocols, or event infrastructure. Each callback is a plain `Callable`
  that can be a function, lambda, method, or any callable object.
- Adding a new UI surface (TUI, web, JSON-lines) requires only writing new callback functions and passing them to the
  orchestrator constructor. No orchestrator modifications needed.
- The `IterationResult` dataclass provides a rich data payload to `on_iteration_end`, including output text, exit code,
  duration, detected signals, and log file path -- everything a UI needs to render progress.

### Negative

- Callbacks are fire-and-forget: the orchestrator calls them and ignores exceptions. A failing callback (e.g., a broken
  Rich formatter) could crash the orchestrator unless the callback implementation handles its own errors.
- Adding a new lifecycle event (e.g., `on_loop_start`, `on_error`) requires adding a new parameter to `__init__`, which
  is a breaking change for any code that constructs an `Orchestrator` directly. The keyword-only syntax (`*,`) mitigates
  this somewhat.
- Callbacks cannot return values or influence orchestrator behavior. If a UI wants to implement "pause on error" or "
  prompt for retry," the callback mechanism is insufficient -- a richer interaction protocol would be needed.

### Neutral

- The three callback functions in `typer_app.py` are module-level functions (not methods on a class). This is a
  deliberate simplicity choice -- they close over the module-level `console` object and do not need instance state.
- The `IterationResult` dataclass is defined in `ralph/app/orchestrator.py` alongside the `Orchestrator` class. It
  serves dual duty as an internal result type and as the callback payload, keeping the interface surface small.
- The callback-based design does not preclude adding an observer or event bus pattern later. Callbacks can be wrapped to
  dispatch events if the need arises.

## References

- [ralph/app/orchestrator.py](../../ralph/app/orchestrator.py) -- `Orchestrator.__init__()` with callback parameters,
  `IterationResult` dataclass, null-safe callback invocations in `_run_phase()`
- [ralph/adapters/cli/typer_app.py](../../ralph/adapters/cli/typer_app.py) -- `on_iteration_start()`,
  `on_iteration_end()`, `on_phase_complete()` callback implementations using Rich console; constructor wiring in the
  `run` command
