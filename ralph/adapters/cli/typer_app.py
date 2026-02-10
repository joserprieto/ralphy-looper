"""
Typer CLI application - Main entry point for Ralph.

This module provides the CLI interface using Typer. It:
- Parses command-line arguments
- Wires together adapters and application components
- Handles user output formatting
"""

from __future__ import annotations

import asyncio
import shutil
import sys
from pathlib import Path

import typer
from rich.console import Console

from ralph import __version__
from ralph.adapters.backends import REGISTRY, get_backend
from ralph.adapters.config import YamlConfigLoader
from ralph.adapters.logging import FileIterationLogger
from ralph.adapters.state import FileStateManager
from ralph.adapters.verification.backend_verifier import BackendVerifier
from ralph.app.orchestrator import Orchestrator
from ralph.ports.config import ConfigError, OrchestratorConfig
from ralph.ports.status import LoopPhaseState, LoopStatus
from ralph.ports.verification import VerificationPort

app = typer.Typer(
    name="ralph",
    help="Ralph Loop Orchestrator - Run AI coding assistants in a loop",
    add_completion=False,
)

console = Console()


def print_banner(message: str) -> None:
    """Print a formatted banner."""
    line = "=" * 60
    console.print(f"\n[bold cyan]{line}[/]")
    console.print(f"  [bold]{message}[/]")
    console.print(f"[bold cyan]{line}[/]\n")


@app.command()
def run(
    config: Path = typer.Argument(
        Path("ralph.yaml"),
        help="Configuration file path",
        exists=False,  # We validate ourselves for better error messages
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        "-n",
        help="Validate config and pre-flight checks without running",
    ),
    quiet: bool = typer.Option(
        False,
        "--quiet",
        "-q",
        help="Suppress backend output streaming",
    ),
    skip_verification: bool = typer.Option(
        False,
        "--skip-verification",
        help="Skip phase verification even when configured",
    ),
) -> None:
    """
    Run the Ralph Loop orchestrator.

    Executes phases sequentially until completion signals are detected
    or limits are reached. State is persisted to disk for recovery.
    """
    # Load configuration
    loader = YamlConfigLoader()
    try:
        orchestrator_config = loader.load(config)
    except ConfigError as e:
        console.print(f"[bold red]Configuration error:[/] {e}")
        raise typer.Exit(2) from None

    # Pre-flight checks
    errors = _preflight_checks(orchestrator_config)
    if errors:
        console.print("[bold red]Pre-flight failed:[/]")
        for error in errors:
            console.print(f"  [red]x[/] {error}")
        raise typer.Exit(3)

    if dry_run:
        console.print("[bold green]Configuration valid[/]")
        console.print("[bold green]All pre-flight checks passed[/]")
        raise typer.Exit(0)

    exit_code = _run_orchestrator(
        orchestrator_config, quiet=quiet, skip_verification=skip_verification
    )

    # Report result
    if exit_code == 0:
        console.print("\n[bold green]Loop completed successfully[/]")
    elif exit_code == 1:
        console.print("\n[bold yellow]Max iterations/runtime reached[/]")
    elif exit_code == 4:
        console.print("\n[bold red]Too many consecutive errors[/]")
    elif exit_code == 5:
        console.print("\n[bold red]Health check abort: backend appears hung[/]")
    elif exit_code == 6:
        console.print("\n[bold red]Verification failed[/]")
    elif exit_code == 130:
        console.print("\n[bold yellow]Interrupted - state saved[/]")

    raise typer.Exit(exit_code)


@app.command()
def version() -> None:
    """Show version information."""
    console.print(f"ralph {__version__}")


@app.command()
def status(
    config: Path = typer.Argument(
        Path("ralph.yaml"),
        help="Configuration file path",
        exists=False,
    ),
) -> None:
    """Display current orchestration state."""
    loader = YamlConfigLoader()
    try:
        orchestrator_config = loader.load(config)
    except ConfigError as e:
        console.print(f"[bold red]Configuration error:[/] {e}")
        raise typer.Exit(2) from None

    state_manager = FileStateManager(orchestrator_config.state_dir)
    state = state_manager.load()

    # Check if state file exists
    state_file = orchestrator_config.state_dir / "state.json"
    if not state_file.exists():
        console.print("[yellow]No state found[/] — orchestrator has not been run yet.")
        raise typer.Exit(0)

    # Determine current phase
    if state.phase_index < len(orchestrator_config.phases):
        phase = orchestrator_config.phases[state.phase_index]
        phase_display = f"{phase.name or phase.id} (index {state.phase_index})"
    else:
        phase_display = f"All phases completed (index {state.phase_index})"

    console.print("[bold]Ralph Orchestrator Status[/]")
    console.print(f"  Phase:              {phase_display}")
    console.print(f"  Iteration:          {state.iteration}")
    console.print(f"  Consecutive errors: {state.consecutive_errors}")
    console.print(f"  State file:         {state_file}")


@app.command()
def reset(
    config: Path = typer.Argument(
        Path("ralph.yaml"),
        help="Configuration file path",
        exists=False,
    ),
    force: bool = typer.Option(
        False,
        "--force",
        "-f",
        help="Skip confirmation prompt",
    ),
) -> None:
    """Reset state to start fresh."""
    loader = YamlConfigLoader()
    try:
        orchestrator_config = loader.load(config)
    except ConfigError as e:
        console.print(f"[bold red]Configuration error:[/] {e}")
        raise typer.Exit(2) from None

    state_file = orchestrator_config.state_dir / "state.json"
    if not state_file.exists():
        console.print("[yellow]No state to reset[/] — state file does not exist.")
        raise typer.Exit(0)

    if not force:
        confirm = typer.confirm("Are you sure you want to reset the orchestrator state?")
        if not confirm:
            console.print("[dim]Cancelled[/]")
            raise typer.Exit(0)

    state_manager = FileStateManager(orchestrator_config.state_dir)
    state_manager.reset()
    console.print("[bold green]State reset successfully[/]")


@app.command()
def init(
    path: Path = typer.Argument(
        Path("."),
        help="Directory to initialize (default: current directory)",
    ),
    force: bool = typer.Option(
        False,
        "--force",
        "-f",
        help="Overwrite existing files",
    ),
) -> None:
    """
    Initialize a new Ralph project structure.

    Creates the directory structure and template configuration files
    needed to run Ralph Loop orchestrator.
    """
    # Resolve to absolute path
    project_dir = path.resolve()

    # Check if directory exists
    if not project_dir.exists():
        project_dir.mkdir(parents=True)
        console.print(f"[green]Created directory:[/] {project_dir}")
    elif not project_dir.is_dir():
        console.print(f"[red]Error:[/] {project_dir} is not a directory")
        raise typer.Exit(1)

    # Define structure
    dirs = ["prompts", "state", "logs", "output"]
    files = {
        "ralph.yaml": _get_template_config(),
        "prompts/phase-01-main.md": _get_template_prompt(),
    }

    # Create directories
    for dir_name in dirs:
        dir_path = project_dir / dir_name
        if not dir_path.exists():
            dir_path.mkdir(parents=True)
            console.print(f"[green]Created:[/] {dir_name}/")
        else:
            console.print(f"[dim]Exists:[/] {dir_name}/")

    # Create files
    for file_name, content in files.items():
        file_path = project_dir / file_name
        if file_path.exists() and not force:
            console.print(f"[yellow]Skipped:[/] {file_name} (use --force to overwrite)")
        else:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content)
            console.print(f"[green]Created:[/] {file_name}")

    console.print(f"\n[bold green]Ralph project initialized in {project_dir}[/]")
    console.print("\n[dim]Next steps:[/]")
    console.print("  1. Edit ralph.yaml to configure your project")
    console.print("  2. Edit prompts/phase-01-main.md with your prompt")
    console.print("  3. Run: ralph run ralph.yaml")


def _get_template_config() -> str:
    """Return template ralph.yaml content."""
    return """# Ralph Loop Orchestrator Configuration
version: "1.0.0"

project:
  name: "my-project"
  description: "Project description"

orchestrator:
  max_iterations: 30
  completion_signal: "LOOP_COMPLETE"
  phase_completion_signal: "PHASE_COMPLETE"
  # max_consecutive_errors: 3          # Abort after N consecutive backend failures
  # health_check_interval_seconds: 30  # Health check frequency
  # health_timeout_multiplier: 2.0     # Unhealthy if no heartbeat for timeout * multiplier
  # max_log_files: 100                 # Max log files to keep (0 = unlimited)
  # retry_base_delay_seconds: 1.0     # Base delay for exponential backoff on error
  # retry_max_delay_seconds: 60.0     # Maximum retry delay

# Available backends: claude, gemini, codex
backend:
  name: "claude"  # Options: claude | gemini | codex
  # Uncomment to override command or flags:
  # command: "claude"
  # flags: ["-p", "--dangerously-skip-permissions"]
  #
  # Backend defaults:
  #   claude: command=claude, flags=[-p, --dangerously-skip-permissions], mode=stdin
  #   gemini: command=gemini, flags=[--yolo], mode=stdin
  #   codex:  command=codex,  flags=[--full-auto], mode=file

paths:
  prompts_dir: "prompts"
  state_dir: "state"
  output_dir: "output"
  logs_dir: "logs"

phases:
  - id: "phase-01"
    name: "Main Phase"
    prompt: "prompts/phase-01-main.md"
    max_iterations: 10
"""


def _get_template_prompt() -> str:
    """Return template prompt content."""
    return """# Phase 01: Main Phase

## Context

Describe the context and background for this task.

## Objective

Clearly state what should be accomplished in this phase.

## Deliverables

- [ ] Deliverable 1
- [ ] Deliverable 2

## Completion Signal

When the objectives are complete, output:

```
PHASE_COMPLETE: phase-01
```
"""


_DANGEROUS_FLAGS = {"--dangerously-skip-permissions", "--yolo", "--full-auto"}


def _run_orchestrator(
    config: OrchestratorConfig,
    *,
    quiet: bool = False,
    skip_verification: bool = False,
) -> int:
    """Run the orchestrator."""
    # Warn about permissive flags
    active = _DANGEROUS_FLAGS & set(config.backend_flags or ())
    if active:
        console.print(
            f"[bold yellow]Warning: Running with permissive flags: {', '.join(sorted(active))}[/]"
        )

    backend = get_backend(
        config.backend_name,
        command=config.backend_command,
        flags=config.backend_flags,
        prompt_mode=config.backend_prompt_mode,
        output_format=config.backend_output_format,
    )
    state_manager = FileStateManager(config.state_dir)
    log_port = FileIterationLogger(
        logs_dir=config.logs_dir,
        max_log_files=config.max_log_files,
        backend_name=backend.name,
    )

    # Create verification agents from configured backends
    verifiers: list[VerificationPort] = []
    if config.verify_phases and config.verification_backends and not skip_verification:
        for vb_name in config.verification_backends:
            try:
                vb = get_backend(
                    vb_name,
                    command=config.backend_command if vb_name == config.backend_name else None,
                    flags=config.backend_flags if vb_name == config.backend_name else None,
                    prompt_mode=config.backend_prompt_mode,
                )
                verifiers.append(
                    BackendVerifier(
                        vb, timeout=config.backend_timeout_seconds, work_dir=config.state_dir
                    )
                )
            except KeyError:
                console.print(f"[bold yellow]Warning: Unknown verification backend: {vb_name}[/]")

    def on_status(status: LoopStatus) -> None:
        if status.state == LoopPhaseState.EXECUTING:
            console.print(f"\n[bold yellow]>>> Iteration {status.iteration} [{status.phase}][/]")
        elif status.state == LoopPhaseState.VERIFYING:
            console.print(f"[bold cyan]Verifying: {status.phase}[/]")
        elif status.state == LoopPhaseState.COMPLETED:
            console.print(f"[bold green]Completed: {status.phase}[/]")
        elif status.state == LoopPhaseState.ERROR:
            console.print(f"[bold red]Error: {status.output_preview}[/]")

    def _on_output(line: str) -> None:
        console.print(line, end="", highlight=False, markup=False)

    orchestrator = Orchestrator(
        config=config,
        backend=backend,
        state_manager=state_manager,
        on_status_change=on_status,
        on_output=None if quiet else _on_output,
        log_port=log_port,
        verifiers=verifiers if verifiers else None,
        skip_verification=skip_verification,
    )

    # Show current phase (read state to show correct phase when resuming)
    state = state_manager.load()
    current_phase_idx = min(state.phase_index, len(config.phases) - 1)
    phase = config.phases[current_phase_idx]
    print_banner(f"Ralph Loop - {phase.name or phase.id}")
    console.print(f"[dim]Backend: {backend.name}[/]")
    console.print(f"[dim]Prompt: {phase.prompt}[/]")
    if config.backend_output_format == "stream-json":
        console.print("[dim]Output format: stream-json[/]")
    console.print(f"[dim]Max iterations: {phase.max_iterations or config.max_iterations}[/]")
    if verifiers:
        console.print(f"[dim]Verification: {len(verifiers)} verifier(s)[/]")

    return asyncio.run(orchestrator.run())


def _preflight_checks(config: OrchestratorConfig) -> list[str]:
    """Run pre-flight checks and return list of errors."""

    errors: list[str] = []

    # Python version
    if sys.version_info < (3, 11):
        errors.append(f"Python 3.11+ required (found {sys.version})")

    # Backend available
    backend_cmd = config.backend_command or config.backend_name
    if not shutil.which(backend_cmd):
        errors.append(f"Backend not found in PATH: {backend_cmd}")

    # Phase prompts exist
    for phase in config.phases:
        if not phase.prompt.exists():
            errors.append(f"Phase {phase.id}: Prompt not found: {phase.prompt}")

    # Verification backends exist in registry
    if config.verify_phases:
        for vb_name in config.verification_backends:
            if vb_name not in REGISTRY:
                errors.append(f"Verification backend not found: {vb_name}")

        # Phase-level verification prompt files exist
        for phase in config.phases:
            if phase.verification_prompt is not None and not phase.verification_prompt.exists():
                errors.append(
                    f"Phase {phase.id}: Verification prompt not found: {phase.verification_prompt}"
                )

    # Writable directories
    for dir_name, dir_path in [
        ("state_dir", config.state_dir),
        ("logs_dir", config.logs_dir),
    ]:
        try:
            dir_path.mkdir(parents=True, exist_ok=True)
            test_file = dir_path / ".write_test"
            test_file.touch()
            test_file.unlink()
        except (PermissionError, OSError) as e:
            errors.append(f"Cannot write to {dir_name}: {e}")

    return errors


# For running directly: python -m ralph.adapters.cli.typer_app
if __name__ == "__main__":
    app()
