# ADR-015: Real-Time Output Streaming via Async Pipe Tee

**Status**: Accepted
**Date**: 2026-02-09
**Deciders**: Ralph Genesis Team

## Context

Prior to v0.5.0, `BaseBackend.execute()` used `process.communicate()` to capture backend output. This method buffers
**all** stdout and stderr until the process terminates, meaning users saw nothing during execution — only
">>> Iteration N" followed by silence until the iteration completed.

For long-running backend calls (common with LLM CLIs that can run for minutes), this lack of real-time feedback was
the most requested improvement. Users had no way to monitor progress or verify the backend was working correctly without
tailing log files in a separate terminal.

## Decision

Replace `process.communicate()` with an **async pipe tee** pattern:

1. **stdout** is read line-by-line via `async for raw_line in process.stdout`, with each line passed to an optional
   `on_output: Callable[[str], None]` callback *and* appended to an in-memory buffer.
2. **stderr** is read in bulk (`process.stderr.read()`) after stdout is fully drained.
3. The combined stdout + stderr buffer is returned as before for signal detection and logging.
4. The callback is **sync** (`Callable[[str], None]`), consistent with the existing `on_status_change` pattern (ADR-006).
5. When stdin is needed (e.g., Gemini's stdin mode), the data is written and the pipe closed **before** reading stdout.

The callback flows from the CLI layer through the Orchestrator to the backend:

- CLI creates `_on_output(line)` that calls `console.print(line, end="", ...)`.
- Orchestrator stores it as `self._on_output` and passes it to `backend.execute(on_output=self._on_output)`.
- A `--quiet` / `-q` flag suppresses streaming by passing `on_output=None`.

## Alternatives Considered

| Alternative                          | Pros                                                | Cons                                                                  | Verdict      |
|--------------------------------------|-----------------------------------------------------|-----------------------------------------------------------------------|--------------|
| `process.communicate()` (status quo) | Simple, no pipe management                          | Zero real-time output, users blind during execution                   | Rejected     |
| PTY allocation (`pty.openpty()`)     | Preserves terminal escape codes, color              | Complex, platform-dependent, breaks signal detection                  | Rejected     |
| Concurrent stdout+stderr readers     | Avoids potential stderr pipe buffer deadlock         | Unnecessary complexity for current use case (LLM CLIs write little to stderr) | Deferred v0.6 |
| Async callback (`Callable[[str], Awaitable[None]]`) | More flexible for async consumers        | Adds `await` overhead per line, inconsistent with `on_status_change`  | Rejected     |

## Consequences

### Positive

- Users see real-time backend output during execution.
- Signal detection remains unchanged (operates on accumulated buffer after process exit).
- Backward compatible: `on_output=None` (the default) preserves the previous silent behavior.
- Callback exceptions are caught and silently ignored, preventing user callback bugs from crashing execution.

### Negative

- If a backend writes large amounts to stderr without stdout draining, the stderr pipe buffer could theoretically fill.
  Mitigated by the observation that LLM CLIs write very little to stderr. A concurrent reader is planned for v0.6 if
  needed.
- Backends that don't flush stdout line-by-line (e.g., using block buffering) may not stream smoothly. Shell `echo`
  commands flush by default; Python scripts need `flush=True` or `-u` flag.

### Neutral

- The `--quiet` flag provides an explicit opt-out for CI/automation use cases where streaming output is noise.
- Output truncation (`MAX_OUTPUT_BYTES`) still applies to the accumulated buffer.
