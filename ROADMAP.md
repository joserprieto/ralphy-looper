# Roadmap

Development roadmap for Ralphy Looper.

Want to help? Pick something from the **Planned Features** below and open a PR.
See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## Current Version: v0.7.2

Multi-phase AI orchestration with stream-json output parsing, composition-based
backends, multi-agent verification, and 375 tests across 3 Python versions.

Key capabilities:

- **Multi-backend orchestration** — Claude, Gemini, Codex via subprocess
- **Multi-phase workflows** — YAML-driven, with per-phase prompts and iteration limits
- **Verification agents** — Concurrent multi-agent consensus (all, majority, any)
- **Stream-JSON parsing** — Claude CLI structured output with execution metadata
- **Crash recovery** — State persistence, exponential backoff, SIGTERM escalation
- **Real-time output streaming** — Live backend output with `--quiet` mode

See [CHANGELOG.md](CHANGELOG.md) for full version history.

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
  - Respects `--quiet` / `--verbose` flags
- [ ] **Phase summary panel** — Post-phase summary with key metrics
  - Iterations used, time elapsed, output size
  - Verification result (if enabled)

### v1.0.0 — Pre-flight Checks + Production Readiness

- [ ] **Usage quota check** — Query Claude API before starting loop
- [ ] **Multi-account support** — Native support for multiple Claude accounts
- [ ] **Subagent support** — Allow Claude to use Task tool
  - Model selection for subagents
  - `--enable-subagents` flag
- [ ] **PyPI publication** — `pip install ralphy-looper`

## Known Limitations

### Codex CLI as verification agent

Codex CLI produces ~32 chars of output and never emits the `VERIFICATION_RESULT`
marker when used as a verification agent. Root cause under investigation.

**Workaround**: Use `majority` consensus with Claude + Gemini (2 of 3 agents).
Validated live: Gemini PASS, Claude PASS, Codex FAIL — majority advances correctly.

## Future Ideas

- [ ] **Parallel phase execution** — Run independent phases concurrently
- [ ] **Web dashboard** — Browser-based monitoring UI
- [ ] **Webhook notifications** — Slack/Discord alerts on completion
- [ ] **Cost estimation** — Estimate API costs before running
- [ ] **Checkpoint/resume** — Save state mid-phase for recovery

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on submitting features and bug fixes.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history.
