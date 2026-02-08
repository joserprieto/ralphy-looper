# Roadmap

Development roadmap for Ralph Orchestrator.

## Current Version

**v0.3.0** - Stable release with Clean Architecture + async support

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

## Known Issues

### Bugs

| Issue | Location | Description | Priority |
|-------|----------|-------------|----------|
| Header shows wrong phase | `typer_app.py` | Startup banner always displays `phases[0]` instead of current phase when resuming. Iteration counter is correct. | Medium |

## Planned Features

### v0.4.0 - CLI Improvements

- [ ] **Fix header phase display** - Show current phase name when resuming
- [ ] **`ralph status` command** - Display current state (phase, iteration, elapsed time)
- [ ] **`ralph reset` command** - Reset state files to start fresh

### v0.5.0 - Pre-flight Checks

- [ ] **Usage quota check** - Query Claude API before starting loop
  - See: [docs/claude-usage-api.md](docs/claude-usage-api.md)
- [ ] **Multi-account support** - Native support for multiple Claude accounts
  - See: [docs/multi-account.md](docs/multi-account.md)

### v0.6.0 - Progress Visualization

- [ ] **ASCII progress bar** - Real-time visual feedback during execution

### v0.7.0 - Subagent Support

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
