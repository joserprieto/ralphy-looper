# ADR-005: Signal-based Phase/Loop Completion Detection

**Status**: Accepted
**Date**: 2026-02-08
**Deciders**: Ralph Genesis Team

## Context

The Ralph Orchestrator runs AI coding assistants in a loop, executing the same prompt repeatedly until the task is "
done." The fundamental challenge is determining when the AI backend has successfully completed its work for a given
phase or the entire loop.

AI coding assistants produce unstructured, variable-length text output. Their exit codes are not reliable completion
indicators -- a backend may exit with code 0 even when it has not finished the task (e.g., it ran out of context window)
or exit with a non-zero code despite completing the work (e.g., a linter warning in the output). The orchestrator cannot
parse the semantic content of AI output to determine task completion.

The orchestrator supports two levels of completion:

- **Phase completion**: The current phase is done; advance to the next phase.
- **Loop completion**: All work is done; stop the entire orchestration loop.

## Decision

We use **signal-based completion detection**: the orchestrator scans the AI backend's combined stdout+stderr output for
configurable signal strings.

1. **Two configurable signals** are defined in `OrchestratorConfig`:
    - `completion_signal` (default: `"LOOP_COMPLETE"`) -- indicates the entire loop should terminate successfully.
    - `phase_completion_signal` (default: `"PHASE_COMPLETE"`) -- indicates the current phase is complete, advancing to
      the next.

2. **Signal detection** is performed by the `_detect_signals()` method in the `Orchestrator`:

   ```python
   def _detect_signals(self, output: str) -> list[str]:
       signals = []
       if self._config.completion_signal in output:
           signals.append("LOOP_COMPLETE")
       if self._config.phase_completion_signal in output:
           signals.append("PHASE_COMPLETE")
       return signals
   ```

   Detection uses simple substring matching (`in` operator), not regex or structured parsing.

3. **Signal priority**: `LOOP_COMPLETE` takes precedence over `PHASE_COMPLETE`. If both are present in the same output,
   the loop terminates entirely (exit code 0).

4. **Prompt-driven protocol**: The AI backend is instructed to output these signal strings via the phase prompt file.
   The prompt template includes instructions like:

   ```
   When the objectives are complete, output:
   PHASE_COMPLETE: phase-01
   ```

5. **Fallback termination**: If no signal is ever detected, the loop terminates when `max_iterations` or
   `max_runtime_minutes` is reached (exit code 1).

## Alternatives Considered

| Alternative                                                       | Pros                                                                                                                                                                                                                                                      | Cons                                                                                                                                                                                                                                                                            | Verdict                                                              |
|-------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------|
| **Signal strings in output (chosen)**                             | Works with any backend that produces text output; no backend-specific integration needed; signals are configurable per project; simple substring matching is robust and fast; the AI can be explicitly instructed to emit signals; human-readable in logs | Requires the AI to reliably follow prompt instructions; false positives if the signal string appears in unrelated output (e.g., code that contains "LOOP_COMPLETE" as a string); no structured metadata alongside the signal                                                    | **Selected**                                                         |
| Exit code based detection                                         | Standard Unix convention; no output parsing needed; backend already returns exit codes; simple to implement                                                                                                                                               | AI backends do not use exit codes to communicate task completion semantics; exit code 0 means "process ran successfully," not "task is done"; different backends use different exit code conventions; cannot distinguish phase-complete from loop-complete via a single integer | Rejected: exit codes do not carry task-completion semantics          |
| File marker based detection                                       | Persistent evidence of completion; can include structured metadata (JSON); no output parsing; works even if output is lost                                                                                                                                | Requires filesystem coordination between orchestrator and backend; the AI must know where to write the marker file; race conditions if the file is checked before the backend finishes writing; adds filesystem coupling between orchestrator and backend                       | Rejected: introduces filesystem coupling and coordination complexity |
| Time-based / heuristic detection (no output for N seconds = done) | Requires no cooperation from the backend; works with any tool                                                                                                                                                                                             | Completely unreliable; AI backends have variable thinking/processing times; network latency can cause false positives; cannot distinguish "thinking" from "done"; no way to signal partial completion                                                                           | Rejected: fundamentally unreliable for AI workloads                  |

## Consequences

### Positive

- The signal protocol is backend-agnostic: any CLI tool that produces text output can participate, regardless of its
  exit code conventions.
- Signal strings are configurable per project via `ralph.yaml`, allowing teams to use domain-specific completion
  markers.
- The detection logic is trivial (two substring checks per iteration), adding negligible overhead.
- Signals appear in iteration logs, making it easy to audit when and why the loop terminated.
- The prompt-driven approach gives users full control over when completion is declared -- they craft the prompt
  instructions that tell the AI when to emit the signal.

### Negative

- Relies on the AI backend faithfully following prompt instructions. If the AI ignores or forgets the signal
  instruction, the loop runs to `max_iterations`.
- False positives are possible if the signal string appears in generated code, documentation, or error messages.
  Choosing distinctive signal strings (e.g., `"RALPH_LOOP_COMPLETE_7f3a"`) mitigates this but is not enforced.
- No structured payload accompanies the signal. The orchestrator knows the phase is "done" but receives no metadata
  about what was accomplished.

### Neutral

- The signal detection operates on the combined stdout+stderr output, not on a separate control channel. This simplifies
  implementation but means the signal must be in the text stream.
- Both signals are checked on every iteration. Detecting `PHASE_COMPLETE` when there is only one phase is effectively
  equivalent to `LOOP_COMPLETE` -- the orchestrator advances past the last phase and exits with code 0.
- The configurable defaults (`LOOP_COMPLETE` and `PHASE_COMPLETE`) were chosen for readability in logs and prompts. They
  are all-caps to stand out visually in mixed output.

## References

- [ralph/app/orchestrator.py](../../ralph/app/orchestrator.py) -- `_detect_signals()` method and signal handling in
  `_run_phase()`
- [ralph/ports/config.py](../../ralph/ports/config.py) -- `OrchestratorConfig.completion_signal` and
  `phase_completion_signal` fields
- [ralph/adapters/cli/typer_app.py](../../ralph/adapters/cli/typer_app.py) -- Template prompt showing signal instruction
  pattern
