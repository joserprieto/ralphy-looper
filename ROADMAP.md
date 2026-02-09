# Roadmap

Development roadmap for Ralph Orchestrator.

## Current Version

**v0.5.0** — Output Streaming + Architecture Cleanup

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

### v0.6.0 — Phase Verification Agents

Post-phase validation: after each phase signals completion, one or more **verification
agents** independently confirm the work was actually done. Solves the "premature signal"
problem where a backend emits `PHASE_COMPLETE` without fulfilling all task requirements.

Supports **multi-agent concurrent verification** via `asyncio.gather()` — multiple
backends verify in parallel, with configurable consensus strategy.

**Flow:**
```
Phase N → execute → PHASE_COMPLETE detected
                          │
                     ┌────▼────┐
                     │ Verify  │  asyncio.gather(verifier_1, ..., verifier_N)
                     └────┬────┘
                          │
                    ┌─────▼─────┐
                    │ Consensus │  min_pass / majority / all
                    └─────┬─────┘
                     OK/  │  \KO
                    ┌─────┘   └──────────────┐
                    │                        │
               Phase N+1          Re-run Phase N with
                                  feedback from failing
                                  verifiers (what's missing,
                                  what to fix)
                                        │
                                  max_verification_retries
                                  exceeded? → abort with report
```

On **KO**, the execution agent receives the original phase prompt **plus** the
verification feedback (reason + details from each failing verifier), so it knows
exactly what to fix without repeating work that already passed.

- [ ] **`VerificationPort`** — Contract for verification agents
    - `async def verify(phase: PhaseConfig, output: str) -> VerificationResult`
    - `VerificationResult`: `passed: bool`, `reason: str`, `details: list[str]`
- [ ] **Per-phase `verify` boolean** — Enable/disable verification per phase in config
    - `phases[].verify: true` (default: `false`)
    - Global default: `orchestrator.verify_phases: false`
- [ ] **Multi-agent verification** — Multiple backends verify concurrently
    - `verification_backends: ["claude", "gemini"]` — list of backends (run via `asyncio.gather()`)
    - Single backend shorthand: `verification_backend: "claude"` (sugar for list of one)
    - Per-phase override: `phases[].verification_backends: ["gemini", "codex"]`
    - Allows "committee review" pattern: execute with one, verify with N others
- [ ] **Consensus strategy** — How to aggregate multi-agent results
    - `min_pass: N` — Explicit: exactly N verifiers must pass (full control)
    - Named shorthands (sugar for `min_pass`):
        - `all` → `min_pass: N` (unanimous, maximum rigor)
        - `majority` → `min_pass: floor(N/2)+1` (requires odd number of backends)
        - `any` → `min_pass: 1` (fast, less rigorous)
    - Config-time validation: error if `majority` with even number of backends
    - Configurable globally and per-phase: `verification_consensus: "all"` or `min_pass: 2`
- [ ] **Verification prompt** — What the verifier checks
    - Auto-generated from phase prompt (extract checklist items)
    - Custom override: `phases[].verification_prompt: "prompts/verify-phase-01.md"`
- [ ] **Verification failure handling** — What happens when consensus fails
    - **Feedback loop**: re-run phase with original prompt + verification report
        - Report includes: per-verifier `passed`, `reason`, `details`
        - Only feedback from *failing* verifiers is sent (not passing ones)
        - Execution agent receives actionable context: what's missing, what to fix
    - Abort loop with full verification report after `max_verification_retries`
    - Configurable: `orchestrator.on_verification_failure: "retry" | "abort"`
    - `max_verification_retries` per phase (default: 2)
- [ ] **Verification logging** — Verification results in iteration logs
    - Per-verifier result + aggregated consensus
- [ ] **CLI: `--skip-verification`** — Override flag to skip all verification

Example config:
```yaml
orchestrator:
  verify_phases: true
  verification_backends: ["claude", "gemini", "codex"]  # 3 agents (odd for majority)
  verification_consensus: "majority"                     # 2 of 3 must pass
  on_verification_failure: "retry"
  max_verification_retries: 2

phases:
  - id: "phase-01"
    name: "Scaffolding"
    prompt: "prompts/phase-01.md"
    verify: true
    verification_prompt: "prompts/verify-phase-01.md"  # optional custom prompt
    verification_backends: ["gemini"]                   # override: single verifier
    verification_consensus: "all"                       # with 1 backend, all = any

  - id: "phase-02"
    name: "Core Logic"
    prompt: "prompts/phase-02.md"
    verify: true
    verification_backends: ["claude", "gemini"]         # 2 backends
    min_pass: 2                                         # explicit: both must pass

  - id: "phase-03"
    name: "Polish"
    prompt: "prompts/phase-03.md"
    verify: false  # skip verification for final phase
```

### v0.7.0 — Stream-JSON + Real-time Claude Output

Replace plain-text `-p` mode with Claude's `--output-format stream-json --verbose`
for true real-time progressive output during backend execution.

- [ ] **Stream-JSON event parser** — Parse Claude CLI JSON event stream
    - Event types: `assistant.text`, `tool_use`, `result`, `error`
    - Extract text deltas for progressive display
    - Robust handling of malformed/partial JSON lines
- [ ] **`ClaudeBackend` streaming mode** — Use stream-json when available
    - Auto-detect Claude CLI version for stream-json support
    - Fallback to plain `-p` mode for older versions
- [ ] **Structured output capture** — Richer iteration logs from JSON events
    - Tool use events, token counts, model info
    - Separate assistant text from tool output in logs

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
