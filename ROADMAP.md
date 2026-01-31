# Roadmap

Development roadmap for Ralph Orchestrator.

## Current Version

**v0.3.0** - Stable release with hexagonal architecture

## Known Issues

### Bugs

| Issue | Location | Description | Priority |
|-------|----------|-------------|----------|
| Header shows wrong phase | `typer_app.py:124` | Startup banner always displays `phases[0]` instead of current phase when resuming. Iteration counter is correct. | Medium |

## Planned Features

### v0.4.0 - CLI Improvements

- [ ] **Fix header phase display** - Show current phase name when resuming
- [ ] **`ralph status` command** - Display current state (phase, iteration, elapsed time)
- [ ] **`ralph reset` command** - Reset state files to start fresh

### v0.5.0 - Pre-flight Checks

- [ ] **Usage quota check** - Query Claude API before starting loop
  - Warn if projected usage exceeds available quota
  - Show time until quota reset
  - `--skip-usage-check` flag to bypass
  - See: [docs/claude-usage-api.md](docs/claude-usage-api.md)

- [ ] **Multi-account support** - Native support for multiple Claude accounts
  - `--claude-config-dir` flag for alternate config
  - Auto-detect accounts from `~/.claude*` directories
  - Show account email in pre-flight output
  - Optional: auto-select account with best quota
  - See: [docs/multi-account.md](docs/multi-account.md)

### v0.6.0 - Progress Visualization

- [ ] **ASCII progress bar** - Real-time visual feedback during execution

  ```
  Phase-01 (7 blocks) ─────────────────────────────────────
  [▓▓▓▓▓▓▓] Block 01: Testing Infrastructure  ✅ (402.9s)
  [▓░░░░░░] Block 02: Namespace Factory       ← RUNNING
  [░░░░░░░] Block 03: Helper Factory
  [░░░░░░░] Block 04: Testing Coverage

  Phase-02 (9 blocks) ─────────────────────────────────────
  [░░░░░░░] Blocks 05-13: Pending...
  ```

  Features:
  - Completion time for finished blocks
  - Current iteration indicator (e.g., "iter 2/10")
  - Phase grouping with visual separators
  - Real-time updates during execution

### v0.7.0 - Subagent Support

- [ ] **Enable subagent spawning** - Allow Claude to use Task tool in headless mode
  - Add `--allowedTools` parameter to claude invocation
  - Include `Task` in allowed tools by default
  - Configurable via `ralph.yaml`
  - See: [docs/subagent-support.md](docs/subagent-support.md)

- [ ] **Model selection for subagents** - Optimize cost/quality per task type
  - Main agent: Opus (reasoning, coordination)
  - Exploration subagents: Haiku (fast, cheap)
  - Implementation subagents: Opus (quality)
  - `--subagent-model` flag to override defaults

- [ ] **`--enable-subagents` flag** - Quick toggle for subagent support
  - Sets appropriate `--allowedTools` automatically
  - Documents subagent usage in prompt context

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
