# Usage Guide

Complete guide for installing, configuring, and running Ralph Orchestrator v0.3.0.

---

## Table of Contents

1. [Installation](#installation)
2. [Quick Start](#quick-start)
3. [Configuration](#configuration)
4. [Backends](#backends)
5. [Async Mode](#async-mode)
6. [Exit Codes](#exit-codes)
7. [State Recovery](#state-recovery)
8. [Project Structure](#project-structure)
9. [Logs](#logs)
10. [Troubleshooting](#troubleshooting)

---

## 1. Installation

Ralph requires **Python 3.11+** and one of the supported AI coding assistant CLIs installed on your system (Claude, Gemini, or Codex).

### Install with Poetry (recommended)

```bash
# Clone the repository
git clone https://github.com/joserprieto/ralph-orchestrator.git
cd ralph-orchestrator

# Install with Poetry
poetry install

# Verify installation
poetry run ralph version
```

### Install with pip

```bash
pip install ralph-orchestrator

# Verify installation
ralph version
```

### Install from source

```bash
git clone https://github.com/joserprieto/ralph-orchestrator.git
cd ralph-orchestrator

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

# Install in editable mode
pip install -e .

# Verify installation
ralph version
```

### Prerequisites

Before running Ralph, ensure one of the following backend CLIs is installed and available in your PATH:

| Backend | Install docs |
|---------|-------------|
| Claude  | [claude.ai/docs](https://claude.ai/docs) |
| Gemini  | [ai.google.dev](https://ai.google.dev) |
| Codex   | [platform.openai.com](https://platform.openai.com) |

---

## 2. Quick Start

### Initialize a new project

```bash
ralph init my-project
cd my-project
```

This creates a ready-to-use project structure with a template `ralph.yaml` and a sample prompt file. See [Project Structure](#project-structure) for full details.

### Edit your configuration

Open `ralph.yaml` and set your backend and phases:

```yaml
backend:
  name: "claude"

phases:
  - id: "phase-01"
    name: "Main Phase"
    prompt: "prompts/phase-01-main.md"
    max_iterations: 10
```

### Edit your prompt

Open `prompts/phase-01-main.md` and describe the task you want the AI assistant to perform. End the prompt with a completion signal instruction:

```markdown
When the objectives are complete, output:
PHASE_COMPLETE: phase-01
```

### Run the orchestrator

```bash
# Run with default config file (ralph.yaml)
ralph run

# Run with explicit config path
ralph run ralph.yaml

# Validate configuration without running
ralph run --dry-run ralph.yaml

# Run as a Python module
python -m ralph ralph.yaml
```

---

## 3. Configuration

Ralph is configured through a YAML file (default: `ralph.yaml`). Below is a complete reference of all fields.

### Full configuration reference

```yaml
# Metadata (informational only, not used by the orchestrator)
version: "1.0.0"

project:
  name: "my-project"
  description: "Project description"

# --- Orchestrator settings ---
orchestrator:
  max_iterations: 50          # Default max iterations per phase (default: 50)
  max_runtime_minutes: 60     # Maximum total runtime in minutes (default: 60)
  iteration_delay_seconds: 2  # Delay between iterations in seconds (default: 2)
  completion_signal: "LOOP_COMPLETE"       # Signal that ends the entire loop (default: "LOOP_COMPLETE")
  phase_completion_signal: "PHASE_COMPLETE" # Signal that ends the current phase (default: "PHASE_COMPLETE")
  max_consecutive_errors: 3     # Abort after N consecutive backend failures (default: 3)
  health_check_interval_seconds: 30  # Async mode: health check frequency (default: 30)
  health_timeout_multiplier: 2.0     # Async mode: timeout * multiplier = unhealthy threshold (default: 2.0)

# --- Backend settings ---
backend:
  name: "claude"              # Backend identifier: claude | gemini | codex (required unless command is set)
  command: "claude"           # Override the executable name (optional)
  flags:                      # Override default flags (optional; [] means no flags)
    - "-p"
    - "--dangerously-skip-permissions"
  prompt_mode: "file"         # How to pass the prompt: "file" (as argument) or "stdin" (piped) (default: "file")
  timeout_seconds: 600        # Per-iteration timeout in seconds (default: 600)

# --- Paths ---
paths:
  prompts_dir: "prompts"      # Directory containing prompt files (informational)
  state_dir: "state"          # Directory for state persistence (default: "state")
  output_dir: "output"        # Directory for generated outputs (default: "output")
  logs_dir: "logs"            # Directory for iteration logs (default: "logs")

# --- Phases ---
phases:
  - id: "phase-01"            # Unique identifier (required)
    name: "Requirements"      # Human-readable name (optional, for display)
    prompt: "prompts/phase-01-requirements.md"  # Path to prompt file (required)
    max_iterations: 10        # Per-phase iteration limit, overrides orchestrator.max_iterations (optional)

  - id: "phase-02"
    name: "Implementation"
    prompt: "prompts/phase-02-implementation.md"
    max_iterations: 20
```

### Configuration defaults

If a field is omitted, the following defaults apply:

| Field | Default |
|-------|---------|
| `orchestrator.max_iterations` | `50` |
| `orchestrator.max_runtime_minutes` | `60` |
| `orchestrator.iteration_delay_seconds` | `2` |
| `orchestrator.completion_signal` | `"LOOP_COMPLETE"` |
| `orchestrator.phase_completion_signal` | `"PHASE_COMPLETE"` |
| `orchestrator.max_consecutive_errors` | `3` |
| `orchestrator.health_check_interval_seconds` | `30` |
| `orchestrator.health_timeout_multiplier` | `2.0` |
| `backend.name` | `"claude"` |
| `backend.prompt_mode` | `"file"` |
| `backend.timeout_seconds` | `600` |
| `paths.state_dir` | `"state"` |
| `paths.logs_dir` | `"logs"` |
| `paths.output_dir` | `"output"` |

### Validation rules

- Either `backend.name` or `backend.command` must be provided.
- At least one phase is required.
- Each phase must have both `id` and `prompt`.
- Prompt file paths that are relative are resolved relative to the config file location.

---

## 4. Backends

Ralph uses the Strategy pattern to support multiple AI coding assistant backends. Each backend has sensible defaults that can be overridden in `ralph.yaml`.

### Backend defaults

| Backend | Command | Default Flags | Prompt Mode |
|---------|---------|--------------|-------------|
| `claude` | `claude` | `-p --dangerously-skip-permissions` | `file` (prompt path passed as argument) |
| `gemini` | `gemini` | `--yolo` | `stdin` (prompt content piped to stdin) |
| `codex` | `codex` | `--full-auto` | `file` (prompt path passed as argument) |

### How prompt mode works

- **`file`** -- The prompt file path is appended to the command as an argument. The backend CLI reads the file directly.
  ```
  claude -p --dangerously-skip-permissions prompts/phase-01.md
  ```

- **`stdin`** -- The prompt file content is read by Ralph and piped to the backend's standard input.
  ```
  cat prompts/phase-01.md | gemini --yolo
  ```

### Customizing a backend

Override any default in the `backend` section of `ralph.yaml`:

```yaml
# Use Claude with custom flags
backend:
  name: "claude"
  flags: ["-p", "--verbose"]

# Use a custom command entirely
backend:
  name: "claude"
  command: "/usr/local/bin/claude-nightly"

# Use Gemini with file mode instead of stdin
backend:
  name: "gemini"
  prompt_mode: "file"

# Disable all default flags
backend:
  name: "codex"
  flags: []
```

### Adding a new backend

Ralph uses a registry-based Strategy pattern. To add a new backend:

1. Create a new file in `ralph/adapters/backends/` extending `BaseBackend`.
2. Set `_name`, `_default_command`, `_default_flags`, and `_default_prompt_mode`.
3. Register it in `ralph/adapters/backends/__init__.py` in the `REGISTRY` dict.

---

## 5. Async Mode

Ralph supports an async execution mode that uses `asyncio` for non-blocking orchestration, concurrent health monitoring, and status callbacks.

### Enabling async mode

```bash
ralph run --async-mode ralph.yaml
ralph run -a ralph.yaml
```

### What changes in async mode

| Aspect | Sync mode (default) | Async mode (`--async-mode`) |
|--------|--------------------|-----------------------------|
| Execution | Blocking `subprocess.run()` | Non-blocking `asyncio.create_subprocess_exec()` |
| Health monitoring | None | Concurrent watchdog task checks heartbeat every 30 seconds |
| Status callbacks | `on_iteration_start`, `on_iteration_end`, `on_phase_complete` | Unified `on_status_change` with `LoopStatus` snapshots |
| Hang detection | Timeout per iteration only | Heartbeat timeout (2x `backend_timeout_seconds`) triggers abort with exit code 5 |
| Exit code 5 | Not used | Health check abort (heartbeat timeout) |

### When to use async mode

- **Use async mode** when running long-lived loops where hang detection is critical, or when you need real-time status updates for dashboards or monitoring.
- **Use sync mode** (the default) for simple, short-lived runs where the overhead of async is unnecessary.

### Health checks

In async mode, a watchdog task runs concurrently with the main loop:

- It checks the heartbeat every **30 seconds**.
- If no heartbeat is received within **2x `backend_timeout_seconds`** (default: 1200 seconds), it aborts the loop with exit code **5**.
- The heartbeat is updated at the start and end of each backend execution.

Health status is reported via `LoopStatus` snapshots with a `health` field (`HEALTHY`, `UNHEALTHY`, or `UNKNOWN`).

---

## 6. Exit Codes

Ralph uses exit codes to communicate the outcome of a run:

| Exit Code | Meaning | Description |
|-----------|---------|-------------|
| `0` | Success | Loop completed: `LOOP_COMPLETE` or `PHASE_COMPLETE` signal detected in backend output, and all phases finished. |
| `1` | Limits reached | Maximum iterations per phase or maximum runtime exceeded. |
| `2` | Configuration error | Invalid YAML, missing required fields, or configuration validation failure. |
| `3` | Pre-flight failure | Pre-flight checks failed: Python version too old, backend CLI not found in PATH, prompt files missing, or state/logs directories not writable. |
| `4` | Consecutive errors | Three or more consecutive non-zero exit codes from the backend. |
| `5` | Health check abort | Async mode only. Heartbeat timeout exceeded (backend appears hung). |
| `130` | User interrupt | SIGINT (Ctrl+C) or SIGTERM received. State is saved before exiting so the loop can be resumed. |

---

## 7. State Recovery

Ralph persists its loop state to disk after every iteration, enabling crash recovery and graceful interrupt/resume.

### How state is stored

State is persisted as a single JSON file in the `state_dir` directory (default: `state/`):

| File | Format | Content |
|------|--------|---------|
| `state/state.json` | JSON | `phase_index`, `iteration`, `consecutive_errors` |

Writes are **atomic** (temp file + rename on POSIX) to prevent corruption if the process is killed mid-write. Using a single file eliminates the risk of inconsistent state from partial writes.

The `consecutive_errors` counter is now **persisted** and survives restarts.

> **Backward compatibility:** Ralph can still read legacy `phase_index.txt` + `iteration.txt` files if `state.json` does not exist.

### Crash recovery

If Ralph is interrupted (crash, Ctrl+C, kill), simply re-run the same command:

```bash
ralph run ralph.yaml
```

Ralph will load the saved state and resume from the exact phase and iteration where it stopped.

### Resetting state

To start a fresh run from the beginning, delete the state files:

```bash
rm -rf state/
```

Or programmatically, using the `FileStateManager.reset()` method:

```python
from pathlib import Path
from ralph.app.state import FileStateManager

state_manager = FileStateManager(Path("state"))
state_manager.reset()  # Resets phase_index to 0 and iteration to 1
```

### Resume after interrupt

When Ralph receives SIGINT (Ctrl+C) or SIGTERM, it:

1. Sets a shutdown flag (does not forcefully terminate).
2. Waits for the current iteration to finish (if one is in progress).
3. Saves the current state to disk.
4. Exits with code 130.

Re-running the same command will resume from the saved state.

---

## 8. Project Structure

Running `ralph init my-project` generates the following directory structure:

```
my-project/
├── ralph.yaml                  # Main configuration file
├── prompts/
│   └── phase-01-main.md       # Template prompt for the first phase
├── state/                      # State persistence (auto-managed)
│   └── state.json             # Phase index, iteration, errors (created at runtime)
├── logs/                       # Iteration logs (auto-managed)
│   └── 2025-01-15_14-30-00_phase-01_iter001.log
└── output/                     # Generated outputs (user-managed)
```

### Directory purposes

| Directory | Purpose | Managed by |
|-----------|---------|-----------|
| `prompts/` | Prompt files referenced by phases in `ralph.yaml`. | User |
| `state/` | Loop state files for crash recovery. Automatically created and updated by Ralph. | Ralph (auto) |
| `logs/` | Per-iteration log files. Automatically created after each backend execution. | Ralph (auto) |
| `output/` | Intended for generated artifacts. Created by `ralph init` but not written to by Ralph itself. | User |

### Using `--force`

By default, `ralph init` will not overwrite existing files. Use `--force` to overwrite:

```bash
ralph init --force my-project
```

---

## 9. Logs

Ralph writes a structured log file after every backend iteration.

### Log file location

Logs are written to the `logs_dir` directory (default: `logs/`).

### Log file naming

```
{timestamp}_{phase-id}_iter{NNN}.log
```

Example:

```
2025-01-15_14-30-00_phase-01_iter001.log
2025-01-15_14-35-12_phase-01_iter002.log
2025-01-15_14-40-05_phase-02_iter001.log
```

### Log file format

Each log file contains a structured block with metadata and the full backend output:

```
================================================================================
RALPH LOOP - ITERATION LOG
================================================================================
Timestamp:   2025-01-15T14:30:00.123456
Phase:       phase-01
Iteration:   1
Backend:     claude
Command:     claude -p --dangerously-skip-permissions prompts/phase-01.md
================================================================================

[OUTPUT]
<full stdout + stderr from the backend>

================================================================================
Exit Code:   0
Duration:    45.2s
Signals:     None
================================================================================
```

In async mode, the header reads `RALPH LOOP (ASYNC) - ITERATION LOG`.

When a completion signal is detected, the `Signals` line will show `LOOP_COMPLETE`, `PHASE_COMPLETE`, or both.

---

## 10. Troubleshooting

### Configuration error (exit code 2)

**Symptom:** `Configuration error: Configuration file not found: ralph.yaml`

**Solution:** Ensure `ralph.yaml` exists in the current directory, or pass the correct path:
```bash
ralph run path/to/ralph.yaml
```

---

**Symptom:** `Configuration error: Configuration validation failed: backend.name or backend.command is required`

**Solution:** Add a `backend` section to your `ralph.yaml`:
```yaml
backend:
  name: "claude"
```

---

**Symptom:** `Configuration error: Configuration validation failed: At least one phase is required`

**Solution:** Add at least one phase to your `ralph.yaml`:
```yaml
phases:
  - id: "phase-01"
    prompt: "prompts/phase-01.md"
```

---

### Pre-flight failure (exit code 3)

**Symptom:** `Pre-flight failed: Backend not found in PATH: claude`

**Solution:** Install the backend CLI and ensure it is available in your system PATH. Verify with:
```bash
which claude    # macOS/Linux
where claude    # Windows
```

---

**Symptom:** `Pre-flight failed: Phase phase-01: Prompt not found: prompts/phase-01.md`

**Solution:** Create the missing prompt file, or fix the path in `ralph.yaml`. Prompt paths are resolved relative to the config file location.

---

**Symptom:** `Pre-flight failed: Python 3.11+ required`

**Solution:** Upgrade to Python 3.11 or later:
```bash
python --version
```

---

### Max iterations reached (exit code 1)

**Symptom:** `Max iterations/runtime reached`

**Solution:** The backend did not emit a completion signal within the iteration or time limits. Options:
- Increase `orchestrator.max_iterations` or the per-phase `max_iterations`.
- Increase `orchestrator.max_runtime_minutes`.
- Review your prompt to ensure it instructs the backend to output the completion signal.

---

### Consecutive errors (exit code 4)

**Symptom:** `Too many consecutive errors`

**Solution:** Three consecutive iterations returned non-zero exit codes from the backend. Check:
- The iteration logs in `logs/` for error details.
- That the backend CLI is working correctly when invoked manually.
- That prompt files are valid and readable.

---

### Health check abort (exit code 5)

**Symptom:** The async orchestrator exits with code 5 without completing.

**Solution:** The health check watchdog detected no heartbeat within `2x backend_timeout_seconds`. This typically means the backend process hung. Options:
- Increase `backend.timeout_seconds` if legitimate long-running operations are expected.
- Check that the backend CLI is not hanging (network issues, API rate limits, etc.).

---

### Backend timeout

**Symptom:** Log file shows `[Ralph] Timeout after 600s`

**Solution:** The backend did not complete within `backend.timeout_seconds`. Options:
- Increase `backend.timeout_seconds` in your config.
- Simplify the prompt to reduce execution time.
- Check the backend for issues (network connectivity, API quotas).

---

### Backend not found

**Symptom:** Log file shows `[Ralph] Backend not found: claude`

**Solution:** The backend executable is not installed or not in PATH. Install it and verify:
```bash
which claude
claude --version
```

---

### State corruption

**Symptom:** Ralph behaves unexpectedly on resume (wrong phase or iteration).

**Solution:** Reset the state and start fresh:
```bash
rm -rf state/
ralph run ralph.yaml
```

---

### Permission errors on state or logs directories

**Symptom:** `Pre-flight failed: Cannot write to state_dir: [Errno 13] Permission denied`

**Solution:** Ensure the current user has write permissions to the state and logs directories:
```bash
chmod -R u+w state/ logs/
```

Or configure alternative paths in `ralph.yaml`:
```yaml
paths:
  state_dir: "/tmp/ralph-state"
  logs_dir: "/tmp/ralph-logs"
```
