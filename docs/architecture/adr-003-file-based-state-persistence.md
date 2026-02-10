# ADR-003: File-based State Persistence with Atomic Writes

**Status**: Accepted
**Date**: 2026-02-08
**Deciders**: Ralph Genesis Team

## Context

The Ralph Orchestrator runs long-lived loops that may execute for minutes or hours, invoking AI backends dozens of times
per phase. The process can be interrupted at any time by:

- User pressing Ctrl+C (SIGINT).
- System shutdown or sleep (SIGTERM).
- Backend crash or timeout causing the orchestrator to exit with an error code.
- Power failure or unexpected process termination.

After any interruption, the orchestrator must be able to resume from the correct phase and iteration without
re-executing completed work. This requires persisting at least two values: the current phase index and the current
iteration number within that phase. The `consecutive_errors` counter is intentionally not persisted because it should
reset on restart (a fresh process gets a clean error budget).

The state data is minimal (two integers), writes happen frequently (after every iteration), and the solution must work
on developer laptops without requiring external services.

## Decision

We use **file-based state persistence with atomic writes**:

1. **`StatePort` protocol** (`ralph/ports/state.py`) defines the contract with three methods: `load()` returning a
   `LoopState` dataclass, `save(state)` for persistence, and `reset()` to reinitialize.

2. **`FileStateManager`** (`ralph/app/state.py`) implements `StatePort` using two plain text files in a configurable
   state directory:
    - `phase_index.txt` -- contains a single integer (0-based phase index).
    - `iteration.txt` -- contains a single integer (1-based iteration number).

3. **Atomic writes** are performed via the temp-file-then-rename pattern:

   ```python
   def _atomic_write(self, path: Path, content: str) -> None:
       tmp = path.with_suffix(".tmp")
       tmp.write_text(content + "\n")
       tmp.rename(path)  # Atomic on POSIX
   ```

   On POSIX systems, `rename()` is atomic -- either the new file fully replaces the old one, or the old file remains
   untouched. This prevents half-written state files.

4. **Graceful defaults**: `load()` returns `LoopState(phase_index=0, iteration=1)` if state files do not exist or
   contain invalid data, enabling clean-start behavior without explicit initialization.

## Alternatives Considered

| Alternative                                | Pros                                                                                                                                                                                                                                | Cons                                                                                                                                                                                                                                                   | Verdict                                                     |
|--------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------|
| **File-based with atomic writes (chosen)** | Zero external dependencies; works on all platforms; trivially inspectable (plain text files); atomic rename prevents corruption on POSIX; state directory is human-readable and version-control-friendly; millisecond write latency | Not atomic on all Windows filesystems (NTFS rename is close but not guaranteed); two separate files mean phase and iteration could theoretically be inconsistent if the process dies between the two writes; no built-in locking for concurrent access | **Selected**                                                |
| SQLite database                            | ACID transactions ensure consistency; single file; supports complex queries if state grows; well-tested concurrent access                                                                                                           | External dependency (sqlite3 is stdlib but adds complexity); overkill for two integers; harder to inspect than plain text; database corruption is harder to recover from than replacing a text file; write-ahead log adds filesystem complexity        | Rejected: excessive machinery for two integers              |
| In-memory only (no persistence)            | Simplest implementation; no I/O overhead; no file system side effects                                                                                                                                                               | No crash recovery at all; long orchestration runs would restart from scratch after any interruption; defeats the purpose of a reliable orchestrator                                                                                                    | Rejected: unacceptable for long-running loops               |
| Redis or external key-value store          | Sub-millisecond reads/writes; built-in TTL and expiry; supports distributed orchestrators in the future                                                                                                                             | Requires a running Redis server; external dependency for a CLI tool is a non-starter; network latency for what should be a local operation; massively over-provisioned for two integers on a single machine                                            | Rejected: violates the "zero external services" requirement |

## Consequences

### Positive

- Developers can inspect and manually edit state files with any text editor (e.g., reset iteration by editing
  `iteration.txt`).
- State files are trivially backed up, version-controlled, or copied between machines.
- The atomic write pattern provides crash safety on POSIX systems with effectively zero performance overhead.
- The `FileStateManager` is approximately 75 lines of code with no external dependencies beyond the standard library.
- Default values on missing files mean a clean checkout or deleted state directory automatically starts from the
  beginning.

### Negative

- Two separate files (`phase_index.txt` and `iteration.txt`) are not written in a single atomic transaction. If the
  process is killed between the two writes, the state could be inconsistent (e.g., new phase index with old iteration).
  In practice, this is mitigated because iteration always resets to 1 on phase transitions, so the worst case is
  re-executing one iteration.
- The temp-file-then-rename pattern is POSIX-atomic but not guaranteed atomic on all Windows filesystems. Windows
  support may require `os.replace()` or a platform-specific solution.
- No file locking means running two Ralph instances with the same state directory could corrupt state. This is
  considered a user error (documented, not enforced).

### Neutral

- `consecutive_errors` is part of `LoopState` but is not persisted -- it resets to 0 on every `load()`. This is
  intentional: a restarted process gets a fresh error budget, avoiding permanent "too many errors" states from transient
  failures.
- The state directory defaults to `./state/` relative to the working directory, configurable via `ralph.yaml`. The
  directory is created automatically on first save.

## References

- [ralph/ports/state.py](../../ralph/ports/state.py) -- `StatePort` protocol and `LoopState` dataclass definition
- [ralph/app/state.py](../../ralph/app/state.py) -- `FileStateManager` implementation with atomic writes
- [ralph/app/orchestrator.py](../../ralph/app/orchestrator.py) -- Orchestrator calling `state_manager.load()`, `save()`,
  and `reset()`
- [ralph/ports/config.py](../../ralph/ports/config.py) -- `OrchestratorConfig.state_dir` configuring the state directory
  path
