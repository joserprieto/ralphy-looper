# Roadmap

Development roadmap for Ralph Orchestrator.

## Current Version

**v0.4.2** - Expert panel fixes (security, hardening, CI)

### Completed in v0.4.1 / v0.4.2

- [x] **Security hardening** - SECURITY.md with private disclosure, .env in .gitignore, LICENSE fix
- [x] **Cross-platform atomic writes** - `os.replace()` instead of `Path.rename()`
- [x] **Hexagonal violation fixed** - Eliminated `ralph/app/state.py` shim
- [x] **Dangerous flags warning** - CLI warns on `--dangerously-skip-permissions`, `--yolo`, `--full-auto`
- [x] **Output size limit** - 10 MB cap to prevent memory exhaustion
- [x] **LoopState immutability** - `frozen=True` for value object correctness
- [x] **IterationLogPort** - Logging extracted from Orchestrator via port injection
- [x] **Signal constants** - Magic strings replaced with named constants
- [x] **Multi-Python CI** - Matrix testing on 3.11, 3.12, 3.13
- [x] **Ruff 0.15** - Linter/formatter updated from 0.1.14
- [x] **Node.js dependency documented** - Release tooling prerequisites explicit
- [x] 176 tests (14 new: health check, init CLI, frozen state, log port, output truncation, signal constants, dangerous flags)

### Completed in v0.4.0

- [x] **Async-only unification** - Eliminated all sync code paths; single `Orchestrator` (async-native)
- [x] **CLI: `ralph status`** - Display current orchestration state
- [x] **CLI: `ralph reset`** - Reset state to start fresh
- [x] **Fix header phase display** - Show correct phase when resuming
- [x] **Signal boundary detection (M1)** - Word-boundary regex to prevent false positives
- [x] **Log rotation (M3)** - Configurable `max_log_files` with oldest-first deletion
- [x] **Retry backoff (M4)** - Exponential backoff on backend failures
- [x] **Error classification (M5)** - `ErrorKind` enum for semantic error types
- [x] **Relative paths (M9)** - State/logs/output paths relative to config file
- [x] **SIGTERM escalation (M10)** - Graceful terminate → wait → kill
- [x] **E2E tests** - Pipeline tests with mock shell script backends
- [x] **ADR-014: Testing strategy** - 6-level testing pyramid documented
- [x] **Safety flags documentation** - `--dangerously-skip-permissions` implications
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

### v0.5.0 - Output Streaming + Architecture Cleanup

- [ ] **Real-time output streaming** - Async pipe tee replaces `communicate()` buffering
    - Users see backend output live during each iteration
    - Tee pattern: stream to console AND capture for signal detection
    - Configurable: `--quiet` to suppress streaming, `--verbose` for full output
- [ ] **Extract `_format_log_content()` from mixin** - Fix adapter→app coupling (expert panel recommendation)
    - Move to standalone function or into `FileIterationLogger` directly
    - Eliminates the only hexagonal boundary violation

### v0.6.0 - Progress Visualization

- [ ] **Rich progress display** - Real-time visual feedback during execution
    - Iteration counter, elapsed time, phase progress
    - Integrates with output streaming from v0.5.0
    - Respects `--quiet` / `--verbose` flags

### v0.7.0 - Pre-flight Checks + Multi-account

- [ ] **Usage quota check** - Query Claude API before starting loop
    - See: [docs/claude-usage-api.md](docs/claude-usage-api.md)
- [ ] **Multi-account support** - Native support for multiple Claude accounts
    - See: [docs/multi-account.md](docs/multi-account.md)

### v0.8.0 - Subagent Support

- [ ] **Enable subagent spawning** - Allow Claude to use Task tool
    - See: [docs/subagent-support.md](docs/subagent-support.md)
- [ ] **Model selection for subagents** - Optimize cost/quality per task type
- [ ] **`--enable-subagents` flag** - Quick toggle for subagent support

### Future Ideas

- [ ] **Parallel block execution** - Run independent blocks concurrently
- [ ] **Web dashboard** - Browser-based monitoring UI
- [ ] **Webhook notifications** - Slack/Discord alerts on completion
- [ ] **Cost estimation** - Estimate API costs before running
- [ ] **Checkpoint/resume** - Save state mid-block for recovery
- [ ] **Screaming Architecture** - Reorganize directories by domain concept (when codebase exceeds ~5K LOC)
    - Evaluated by expert panel (v0.4.2): deferred — current hexagonal structure is proportional to project size
    - Re-evaluate when file count exceeds ~50 or multiple bounded contexts emerge

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on submitting features and bug fixes.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history.
