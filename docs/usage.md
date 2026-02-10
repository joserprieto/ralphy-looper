# Usage Guide

Complete guide for installing, configuring, and running Ralph Orchestrator.

---

## Table of Contents

1. [Installation](#1-installation)
2. [Quick Start](#2-quick-start)
3. [Configuration](#3-configuration)
4. [Backends](#4-backends)
5. [CLI Commands](#5-cli-commands)
6. [Exit Codes](#6-exit-codes)
7. [State Recovery](#7-state-recovery)
8. [Project Structure](#8-project-structure)
9. [Logs](#9-logs)
10. [Known Limitations](#10-known-limitations)
11. [Troubleshooting](#11-troubleshooting)

---

## 1. Installation

Ralph requires **Python 3.11+** and one of the supported AI coding assistant CLIs installed on your system (Claude,
Gemini, or Codex).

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

| Backend | Install docs                                       |
|---------|----------------------------------------------------|
| Claude  | [claude.ai/docs](https://claude.ai/docs)           |
| Gemini  | [ai.google.dev](https://ai.google.dev)             |
| Codex   | [platform.openai.com](https://platform.openai.com) |

---

## 2. Quick Start

### Initialize a new project

```bash
ralph init my-project
cd my-project
```

This creates a ready-to-use project structure with a template `ralph.yaml` and a sample prompt file.
See [Project Structure](#8-project-structure) for full details.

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

Open `prompts/phase-01-main.md` and describe the task you want the AI assistant to perform. End the prompt with a
completion signal instruction:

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
  health_check_interval_seconds: 30  # Health check frequency in seconds (default: 30)
  health_timeout_multiplier: 2.0     # Timeout * multiplier = unhealthy threshold (default: 2.0)
  max_log_files: 100                 # Max log files to keep, 0 = unlimited (default: 100)
  retry_base_delay_seconds: 1.0      # Base delay for exponential backoff on error (default: 1.0)
  retry_max_delay_seconds: 60.0      # Maximum retry delay cap in seconds (default: 60.0)

# --- Backend settings ---
backend:
  name: "claude"              # Backend identifier: claude | gemini | codex (required unless command is set)
  command: "claude"           # Override the executable name (optional)
  flags:                      # Override default flags (optional; [] means no flags)
    - "-p"
    - "--dangerously-skip-permissions"
  output_format: "text"        # Output format: "text" (default) or "stream-json" (Claude only)
  prompt_mode: "stdin"        # How to pass the prompt: "stdin" (piped) or "file" (as argument) (per-backend default)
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

| Field                                        | Default            |
|----------------------------------------------|--------------------|
| `orchestrator.max_iterations`                | `50`               |
| `orchestrator.max_runtime_minutes`           | `60`               |
| `orchestrator.iteration_delay_seconds`       | `2`                |
| `orchestrator.completion_signal`             | `"LOOP_COMPLETE"`  |
| `orchestrator.phase_completion_signal`       | `"PHASE_COMPLETE"` |
| `orchestrator.max_consecutive_errors`        | `3`                |
| `orchestrator.health_check_interval_seconds` | `30`               |
| `orchestrator.health_timeout_multiplier`     | `2.0`              |
| `orchestrator.max_log_files`                 | `100`              |
| `orchestrator.retry_base_delay_seconds`      | `1.0`              |
| `orchestrator.retry_max_delay_seconds`       | `60.0`             |
| `backend.name`                               | `"claude"`         |
| `backend.output_format`                      | `"text"`           |
| `backend.prompt_mode`                        | per-backend        |
| `backend.timeout_seconds`                    | `600`              |
| `paths.state_dir`                            | `"state"`          |
| `paths.logs_dir`                             | `"logs"`           |
| `paths.output_dir`                           | `"output"`         |

### Configuration fields reference

#### Orchestrator settings

| Field                         | Type    | Default            | Description                                                      |
|-------------------------------|---------|--------------------|------------------------------------------------------------------|
| `max_iterations`              | `int`   | `50`               | Default maximum iterations per phase                             |
| `max_runtime_minutes`         | `int`   | `60`               | Maximum total runtime in minutes                                 |
| `iteration_delay_seconds`     | `int`   | `2`                | Delay between iterations in seconds                              |
| `completion_signal`           | `str`   | `"LOOP_COMPLETE"`  | Signal string that ends the entire loop                          |
| `phase_completion_signal`     | `str`   | `"PHASE_COMPLETE"` | Signal string that ends the current phase                        |
| `max_consecutive_errors`      | `int`   | `3`                | Abort after N consecutive backend failures (exit code 4)         |
| `health_check_interval_seconds` | `int` | `30`               | Frequency of health check heartbeat monitoring (seconds)         |
| `health_timeout_multiplier`   | `float` | `2.0`              | Unhealthy threshold = `backend_timeout_seconds * multiplier`     |
| `max_log_files`               | `int`   | `100`              | Maximum log files to keep; oldest are deleted first. 0 = unlimited |
| `retry_base_delay_seconds`    | `float` | `1.0`              | Base delay for exponential backoff on consecutive errors         |
| `retry_max_delay_seconds`     | `float` | `60.0`             | Maximum retry delay cap (backoff never exceeds this)             |

#### Retry backoff behavior

When a backend iteration fails (non-zero exit code), Ralph applies an exponential backoff delay before the next retry:

```
delay = min(retry_base_delay_seconds * 2^(consecutive_errors - 1), retry_max_delay_seconds)
```

For example, with the defaults (`base=1.0`, `max=60.0`):

- 1st error: 1.0s delay
- 2nd consecutive error: 2.0s delay
- 3rd consecutive error: abort (if `max_consecutive_errors=3`)

The backoff counter resets to zero after a successful iteration.

#### Log rotation

When `max_log_files` is set to a positive integer, Ralph automatically deletes the oldest log files after each iteration
if the total log count exceeds the limit. Setting `max_log_files: 0` disables rotation and keeps all logs.

### Validation rules

- Either `backend.name` or `backend.command` must be provided.
- At least one phase is required.
- Each phase must have both `id` and `prompt`.
- Prompt file paths that are relative are resolved relative to the config file location.

---

## 4. Backends

Ralph uses the Strategy pattern to support multiple AI coding assistant backends. Each backend has sensible defaults
that can be overridden in `ralph.yaml`.

### Backend defaults

| Backend  | Command  | Default Flags                       | Prompt Mode                             |
|----------|----------|-------------------------------------|-----------------------------------------|
| `claude` | `claude` | `-p --dangerously-skip-permissions` | `stdin` (prompt content piped to stdin) |
| `gemini` | `gemini` | `--yolo`                            | `stdin` (prompt content piped to stdin) |
| `codex`  | `codex`  | `--full-auto`                       | `file` (prompt path passed as argument) |

### Safety flags and `--dangerously-skip-permissions`

The `--dangerously-skip-permissions` flag is a **Claude CLI** flag, not a Ralph flag. It is included in the Claude
backend defaults because Ralph needs Claude to run autonomously in a loop without interactive permission prompts.

**What this flag does:** It tells the Claude CLI to skip all permission checks before executing filesystem and shell
operations. Without it, Claude will prompt for user confirmation on each operation, which breaks automated loop
execution.

**Security implications:** This flag gives the Claude CLI unrestricted access to your filesystem and shell within
the session. You should:

- Run Ralph in an isolated environment (container, VM, or sandboxed directory) when using this flag.
- Review the prompts carefully before running, since the AI will execute actions without confirmation.
- Consider using a project-level `.claude/settings.json` to allowlist specific tools instead, if your use case allows
  manual approval of some operations.

**Using more restrictive configurations:** If you prefer tighter control, you can override the default flags. For
example, to use only the `-p` (print) flag without skipping permissions:

```yaml
backend:
  name: "claude"
  flags: ["-p"]
```

Note that removing `--dangerously-skip-permissions` means Claude will pause for permission prompts, which will cause
iteration timeouts in automated loops unless you configure Claude's project settings to allow the necessary tools.

### How prompt mode works

- **`stdin`** (default for Claude and Gemini) -- The prompt file content is read by Ralph and piped to the backend's
  standard input. This is equivalent to `claude -p "$(cat prompt.md)"` and ensures the backend treats the content as
  direct instructions to execute.

  ```
  cat prompts/phase-01.md | claude -p --dangerously-skip-permissions
  cat prompts/phase-01.md | gemini --yolo
  ```

- **`file`** (default for Codex) -- The prompt file path is appended to the command as an argument.

  ```
  codex --full-auto prompts/phase-01.md
  ```

> **Why Claude uses `stdin`:** When Claude CLI receives a file path as a positional argument, it interprets the file as
> a document to analyze rather than instructions to execute. Using `stdin` mode passes the prompt content directly,
> which Claude interprets as actionable instructions. This is consistent with the standard Claude CLI usage pattern:
> `claude -p "$(cat prompt.md)" --dangerously-skip-permissions`.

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

1. Add an entry to `_BACKEND_CONFIGS` in `ralph/adapters/backends/__init__.py` with `command`, `flags`, and
   `prompt_mode` (use `"stdin"` unless the CLI tool requires a file path argument).
2. If the backend supports stream-json output, add a `StreamProcessor` implementation and register it in
   `get_backend()`.

### Process isolation and termination

Backend processes are launched with `start_new_session=True`, placing them in their own process group. This ensures
that signals (e.g., Ctrl+C) sent to Ralph do not propagate directly to the backend process.

When Ralph needs to terminate a backend (timeout, cancellation, or shutdown), it follows a graceful escalation
sequence:

1. **SIGTERM** is sent to the backend process.
2. Ralph waits up to **5 seconds** for the process to exit.
3. If the process does not exit within 5 seconds, **SIGKILL** is sent to force termination.

---

## 5. CLI Commands

Ralph provides the following CLI commands:

### `ralph run`

Run the orchestrator loop.

```bash
ralph run [CONFIG] [--dry-run] [--quiet]
```

| Argument / Option | Default        | Description                                          |
|-------------------|----------------|------------------------------------------------------|
| `CONFIG`          | `ralph.yaml`   | Path to the configuration file                       |
| `--dry-run`, `-n` | (off)          | Validate config and pre-flight checks without running |
| `--quiet`, `-q`   | (off)          | Suppress real-time backend output streaming           |

```bash
# Run with defaults (streaming output enabled)
ralph run

# Validate only
ralph run --dry-run ralph.yaml

# Run without backend output streaming
ralph run --quiet ralph.yaml
```

#### Output streaming

By default, Ralph streams backend stdout to the terminal in real time as each line is produced. This lets you
monitor backend progress during long-running iterations.

Use `--quiet` / `-q` to suppress this streaming output. Status messages (iteration headers, phase completions,
errors) are always displayed regardless of this flag.

#### Stream-JSON output (Claude only)

When using the Claude backend, you can enable structured JSON streaming for richer
execution metadata:

```yaml
backend:
  name: "claude"
  output_format: "stream-json"
```

This enables token-by-token streaming and captures execution metadata (cost, tokens,
duration, tools used) in iteration log files. See [Stream-JSON Output](streaming.md)
for full details.

### `ralph status`

Display the current orchestration state (phase, iteration, error count).

```bash
ralph status [CONFIG]
```

| Argument | Default      | Description                    |
|----------|--------------|--------------------------------|
| `CONFIG` | `ralph.yaml` | Path to the configuration file |

```bash
ralph status
```

Example output:

```
Ralph Orchestrator Status
  Phase:              Main Phase (index 0)
  Iteration:          5
  Consecutive errors: 0
  State file:         state/state.json
```

If no state file exists (the orchestrator has not been run yet), the command prints a message and exits with code 0.

### `ralph reset`

Reset the orchestrator state to start a fresh run from the beginning.

```bash
ralph reset [CONFIG] [--force]
```

| Argument / Option | Default      | Description                       |
|-------------------|--------------|-----------------------------------|
| `CONFIG`          | `ralph.yaml` | Path to the configuration file    |
| `--force`, `-f`   | (off)        | Skip the confirmation prompt      |

```bash
# Interactive confirmation
ralph reset

# Skip confirmation
ralph reset --force
```

This deletes the `state/state.json` file and resets phase index to 0 and iteration to 1. It is equivalent to running
`rm -rf state/` but safer, as it only removes the state file and does not touch logs or other files.

### `ralph init`

Initialize a new Ralph project structure.

```bash
ralph init [PATH] [--force]
```

| Argument / Option | Default | Description                       |
|-------------------|---------|-----------------------------------|
| `PATH`            | `.`     | Directory to initialize           |
| `--force`, `-f`   | (off)   | Overwrite existing files          |

```bash
ralph init my-project
ralph init --force my-project
```

### `ralph version`

Show version information.

```bash
ralph version
```

---

## 6. Exit Codes

Ralph uses exit codes to communicate the outcome of a run:

| Exit Code | Meaning             | Description                                                                                                                                    |
|-----------|---------------------|------------------------------------------------------------------------------------------------------------------------------------------------|
| `0`       | Success             | Loop completed: `LOOP_COMPLETE` or `PHASE_COMPLETE` signal detected in backend output, and all phases finished.                                |
| `1`       | Limits reached      | Maximum iterations per phase or maximum runtime exceeded.                                                                                      |
| `2`       | Configuration error | Invalid YAML, missing required fields, or configuration validation failure.                                                                    |
| `3`       | Pre-flight failure  | Pre-flight checks failed: Python version too old, backend CLI not found in PATH, prompt files missing, or state/logs directories not writable. |
| `4`       | Consecutive errors  | Three or more consecutive non-zero exit codes from the backend.                                                                                |
| `5`       | Health check abort  | Heartbeat timeout exceeded (backend appears hung).                                                                                             |
| `130`     | User interrupt      | SIGINT (Ctrl+C) or SIGTERM received. State is saved before exiting so the loop can be resumed.                                                 |

### Error classification (ErrorKind)

Ralph classifies backend exit codes into semantic error types, allowing consumers (CLI, callbacks) to react differently:

| ErrorKind           | Exit Code | Description                           |
|---------------------|-----------|---------------------------------------|
| `TIMEOUT`           | `-1`      | Backend exceeded its timeout          |
| `NOT_FOUND`         | `-2`      | Backend executable not found in PATH  |
| `CANCELLED`         | `-3`      | Backend execution was cancelled       |
| `EXECUTION_FAILURE` | `> 0`     | Backend returned a non-zero exit code |
| `UNKNOWN`           | other     | Unrecognized negative exit code       |

Error kinds are available via `ralph.ports.errors.ErrorKind` and `classify_exit_code()`.

---

## 7. State Recovery

Ralph persists its loop state to disk after every iteration, enabling crash recovery and graceful interrupt/resume.

### How state is stored

State is persisted as a single JSON file in the `state_dir` directory (default: `state/`):

| File               | Format | Content                                          |
|--------------------|--------|--------------------------------------------------|
| `state/state.json` | JSON   | `phase_index`, `iteration`, `consecutive_errors` |

Writes are **atomic** (temp file + rename on POSIX) to prevent corruption if the process is killed mid-write. Using a
single file eliminates the risk of inconsistent state from partial writes.

The `consecutive_errors` counter is now **persisted** and survives restarts.

> **Backward compatibility:** Ralph can still read legacy `phase_index.txt` + `iteration.txt` files if `state.json` does
> not exist.

### Crash recovery

If Ralph is interrupted (crash, Ctrl+C, kill), simply re-run the same command:

```bash
ralph run ralph.yaml
```

Ralph will load the saved state and resume from the exact phase and iteration where it stopped.

### Resetting state

To start a fresh run, use the `ralph reset` command:

```bash
ralph reset ralph.yaml
```

Or delete the state files manually:

```bash
rm -rf state/
```

Or programmatically, using the `FileStateManager.reset()` method:

```python
from pathlib import Path
from ralph.adapters.state import FileStateManager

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

| Directory  | Purpose                                                                                       | Managed by   |
|------------|-----------------------------------------------------------------------------------------------|--------------|
| `prompts/` | Prompt files referenced by phases in `ralph.yaml`.                                            | User         |
| `state/`   | Loop state files for crash recovery. Automatically created and updated by Ralph.              | Ralph (auto) |
| `logs/`    | Per-iteration log files. Automatically created after each backend execution.                  | Ralph (auto) |
| `output/`  | Intended for generated artifacts. Created by `ralph init` but not written to by Ralph itself. | User         |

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

When a completion signal is detected, the `Signals` line will show `LOOP_COMPLETE`, `PHASE_COMPLETE`, or both.

### Log rotation

Ralph automatically manages log file count via the `max_log_files` setting:

- When set to a positive integer (default: `100`), Ralph deletes the oldest log files after each iteration if the
  total number of logs exceeds the limit.
- When set to `0`, log rotation is disabled and all log files are kept indefinitely.

To configure log rotation:

```yaml
orchestrator:
  max_log_files: 50   # Keep the most recent 50 log files
```

---

## 10. Known Limitations

### stderr pipe buffering

Ralph reads stdout line-by-line for real-time streaming, but reads stderr in bulk after stdout is fully drained. If a
backend writes a very large amount of data to stderr, the pipe buffer could theoretically fill and cause a deadlock.
In practice, LLM CLIs write very little to stderr. A concurrent stderr reader is planned for a future release if needed.

### Backend stdout buffering

Some backends may use block buffering instead of line buffering for stdout. In this case, output may not stream
smoothly — lines may arrive in bursts rather than one at a time. Shell `echo` commands flush by default. Python
scripts need `flush=True` on `print()` or the `-u` flag for unbuffered output.

---

## 11. Troubleshooting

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

**Solution:** Create the missing prompt file, or fix the path in `ralph.yaml`. Prompt paths are resolved relative to the
config file location.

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

The `retry_base_delay_seconds` and `retry_max_delay_seconds` settings control the exponential backoff between retries.
If the backend needs more time to recover (e.g., rate-limiting), consider increasing these values.

---

### Health check abort (exit code 5)

**Symptom:** The orchestrator exits with code 5 without completing.

**Solution:** The health check watchdog detected no heartbeat within `2x backend_timeout_seconds`. This typically means
the backend process hung. Options:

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
ralph reset --force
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
