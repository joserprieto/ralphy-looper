# Roadmap

Development roadmap for Ralphy Looper.

## Current Version

**v0.7.0** — Stream-JSON + Feedback Extraction

### Completed in v0.7.0

- [x] **Stream-JSON output parsing** — Claude CLI `--output-format stream-json` support (ADR-017)
  - Typed event dataclasses: `StreamEvent`, `TextDeltaEvent`, `AssistantMessageEvent`, `ResultEvent`
  - `ExecutionMetadata` aggregation: model, tokens, cost, duration, tools
  - Config opt-in: `backend.output_format: "stream-json"` (default: "text")
  - Graceful fallback: malformed JSON treated as plain text
- [x] **Execution metadata in logs** — Structured `[EXECUTION METADATA]` section in iteration logs
- [x] **`build_feedback_content()` extraction** — Pure function for verification feedback
- [x] **Architecture diagrams** — Hexagonal, Strategy, Composition Root, Backend lifecycle
  - PlantUML + D2 sources, exported to SVG + PNG
  - Organized by topic: `architecture/`, `backends/`, `verification/`
- [x] ~325 tests (unit, integration, contract, E2E, smoke)

### Refactors Completed in v0.7.0

- [x] **Composition over Inheritance** — Eliminated backend class hierarchy (ADR-018)
  - Removed `ClaudeBackend`, `GeminiBackend`, `CodexBackend`, `_BackendMixin`, `BaseBackend`
  - Single `SubprocessBackend` with configuration injection (name, command, flags, prompt_mode)
  - `get_backend()` factory wires configuration from registry
  - Supersedes ADR-009
- [x] **Strategy for Output Processing** — Replaced Template Method with injected Strategy (ADR-019)
  - Removed `_process_output_line()` hook from backend
  - `ClaudeStreamProcessor` as concrete Strategy class (no Port — Fowler's "Three strikes", N=1)
  - Constructor injection: `SubprocessBackend(line_processor=processor)`
  - Port extracted when second structured-output backend appears (N=2)
- [x] **Stream Events to Adapters Layer** — Corrected hexagonal layer boundaries (ADR-020)
  - Moved Claude NDJSON types (`StreamEvent`, `TextDeltaEvent`, etc.) from `ports/` to `adapters/backends/`
  - Kept `ExecutionMetadata` in `ports/` (genuine domain value object)
  - `parse_stream_line()` moved with the event types it produces

### Completed in v0.6.0

- [x] **Phase Verification Agents** — Multi-agent consensus verification (ADR-016)
  - `VerificationPort` contract with `BackendVerifier` adapter
  - Concurrent multi-agent verification via `asyncio.gather()`
  - Consensus strategies: `all`, `majority`, `any`, `min_pass: N`
  - Feedback loop: re-run phase with verification report on failure
  - CLI: `--skip-verification` flag
- [x] 272 tests

### Completed in v0.5.0

- [x] **Real-time output streaming** — Async pipe tee replaces `communicate()` buffering (ADR-015)
  - `async for raw_line in process.stdout` with sync callback pattern
  - Users see backend output live during each iteration
  - `--quiet` / `-q` flag to suppress streaming
- [x] **Extract `_format_log_content()` from mixin** — Fix adapter→app hexagonal violation
  - Standalone function in `ralph/ports/logging.py`
  - Mixin delegates to standalone; `FileIterationLogger` imports from ports
- [x] 192 tests (16 new: streaming, log format, quiet flag, contract, E2E streaming)

### Completed in v0.4.1 / v0.4.2

- [x] **Security hardening** — SECURITY.md with private disclosure, .env in .gitignore, LICENSE fix
- [x] **Cross-platform atomic writes** — `os.replace()` instead of `Path.rename()`
- [x] **Hexagonal violation fixed** — Eliminated `ralph/app/state.py` shim
- [x] **Dangerous flags warning** — CLI warns on `--dangerously-skip-permissions`, `--yolo`, `--full-auto`
- [x] **Output size limit** — 10 MB cap to prevent memory exhaustion
- [x] **LoopState immutability** — `frozen=True` for value object correctness
- [x] **IterationLogPort** — Logging extracted from Orchestrator via port injection
- [x] **Signal constants** — Magic strings replaced with named constants
- [x] **Multi-Python CI** — Matrix testing on 3.11, 3.12, 3.13
- [x] **Ruff 0.15** — Linter/formatter updated from 0.1.14
- [x] **Node.js dependency documented** — Release tooling prerequisites explicit
- [x] 176 tests (14 new: health check, init CLI, frozen state, log port, output truncation, signal constants, dangerous flags)

### Completed in v0.4.0

- [x] **Async-only unification** — Eliminated all sync code paths; single `Orchestrator` (async-native)
- [x] **CLI: `ralph status`** — Display current orchestration state
- [x] **CLI: `ralph reset`** — Reset state to start fresh
- [x] **Fix header phase display** — Show correct phase when resuming
- [x] **Signal boundary detection (M1)** — Word-boundary regex to prevent false positives
- [x] **Log rotation (M3)** — Configurable `max_log_files` with oldest-first deletion
- [x] **Retry backoff (M4)** — Exponential backoff on backend failures
- [x] **Error classification (M5)** — `ErrorKind` enum for semantic error types
- [x] **Relative paths (M9)** — State/logs/output paths relative to config file
- [x] **SIGTERM escalation (M10)** — Graceful terminate → wait → kill
- [x] **E2E tests** — Pipeline tests with mock shell script backends
- [x] **ADR-014: Testing strategy** — 6-level testing pyramid documented
- [x] **Safety flags documentation** — `--dangerously-skip-permissions` implications
- [x] 162 tests (unit, integration, contract, E2E, smoke)

### Completed in v0.3.0

- [x] Hexagonal architecture with ports and adapters
- [x] Multiple backends: Claude, Gemini, Codex (Strategy pattern)
- [x] Async orchestration with health check watchdog
- [x] Status callbacks for UI integration
- [x] Enterprise foundation (LICENSE, CONTRIBUTING, CI/CD, ADRs)
- [x] Test mothers/fakers infrastructure
- [x] 100+ tests (unit, integration, contract, smoke)
- [x] Convention documentation
- [x] Pre-commit/pre-push hooks

## Planned Features

### v0.8.0 — Bidirectional Stream-JSON

Enable Ralph to send responses back to Claude during execution via
`--input-format stream-json`, enabling human-in-the-loop workflows.

- [ ] **Input stream protocol** — Send user responses via stdin JSON
  - Permission approval forwarding
  - User-provided answers to Claude's questions
- [ ] **Interactive mode** — CLI prompts user when backend requests input
  - Forward Claude's questions to the terminal
  - Relay user responses back to the backend process
- [ ] **Auto-approval rules** — Configurable rules for automatic responses
  - File operations: auto-approve within project directory
  - Shell commands: approve/deny patterns

### v0.9.0 — Progress Visualization

- [ ] **Rich progress display** — Real-time visual feedback during execution
  - Iteration counter, elapsed time, phase progress bar
  - Integrates with output streaming from v0.5.0
  - Respects `--quiet` / `--verbose` flags
- [ ] **Phase summary panel** — Post-phase summary with key metrics
  - Iterations used, time elapsed, output size
  - Verification result (if enabled)

### v1.0.0 — Pre-flight Checks + Production Readiness

- [ ] **Usage quota check** — Query Claude API before starting loop
  - See: [docs/claude-usage-api.md](docs/claude-usage-api.md)
- [ ] **Multi-account support** — Native support for multiple Claude accounts
  - See: [docs/multi-account.md](docs/multi-account.md)
- [ ] **Subagent support** — Allow Claude to use Task tool
  - See: [docs/subagent-support.md](docs/subagent-support.md)
  - Model selection for subagents
  - `--enable-subagents` flag

### Verification Agent Compatibility

- [ ] **Codex CLI verification support** — Investigate and fix Codex as verification agent
  - Codex CLI produces ~32 chars of output and never emits the `VERIFICATION_RESULT` marker
  - Root cause unknown: may be output buffering, prompt mode incompatibility, or Codex CLI limitations
  - Tasks: capture raw Codex output, test with different prompt modes, adjust parser or prompt format
  - Workaround: use `majority` consensus with gemini + claude (2 of 3)
  - Validated live: gemini PASS, claude PASS, codex FAIL (32 chars) — majority advances correctly

### Future Ideas

- [ ] **Parallel phase execution** — Run independent phases concurrently
- [ ] **Web dashboard** — Browser-based monitoring UI
- [ ] **Webhook notifications** — Slack/Discord alerts on completion
- [ ] **Cost estimation** — Estimate API costs before running
- [ ] **Checkpoint/resume** — Save state mid-phase for recovery
- [ ] **Screaming Architecture** — Reorganize directories by domain concept (when codebase exceeds ~5K LOC)
  - Evaluated by expert panel (v0.4.2): deferred — current hexagonal structure is proportional to project size
  - Re-evaluate when file count exceeds ~50 or multiple bounded contexts emerge

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on submitting features and bug fixes.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history.
