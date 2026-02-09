# Roadmap

Development roadmap for Ralph Orchestrator.

## Current Version

**v0.4.0** - Async-only unification + resilience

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

### v0.5.0 - Vertical Slicing + Screaming Architecture

- [ ] **Structural refactor** - Reorganize from horizontal layers to vertical feature slices
    - From: `ports/app/adapters/` (layers)
    - To: `orchestration/backends/config/cli/` (domain slices)
- [ ] **Screaming Architecture** - Top-level directories reveal domain intent

### v0.6.0 - Pre-flight Checks + Output Streaming

- [ ] **Usage quota check** - Query Claude API before starting loop
    - See: [docs/claude-usage-api.md](docs/claude-usage-api.md)
- [ ] **Multi-account support** - Native support for multiple Claude accounts
    - See: [docs/multi-account.md](docs/multi-account.md)
- [ ] **Output streaming** - Real-time output via async pipe tee (replaces `capture_output`)

### v0.7.0 - Progress Visualization

- [ ] **ASCII progress bar** - Real-time visual feedback during execution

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

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on submitting features and bug fixes.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history.
