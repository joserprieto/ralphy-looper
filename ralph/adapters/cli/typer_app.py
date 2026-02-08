"""
Typer CLI application - Main entry point for Ralph.

This module provides the CLI interface using Typer. It:
- Parses command-line arguments
- Wires together adapters and application components
- Handles user output formatting
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import typer
from rich.console import Console

from ralph import __version__
from ralph.adapters.backends import get_backend
from ralph.adapters.config import YamlConfigLoader
from ralph.app.orchestrator import IterationResult, Orchestrator
from ralph.app.state import FileStateManager
from ralph.ports.config import ConfigError, OrchestratorConfig, PhaseConfig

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


def on_iteration_start(iteration: int, max_iter: int, phase: PhaseConfig) -> None:
    """Callback for iteration start."""
    console.print(f"\n[bold yellow]>>> Iteration {iteration}/{max_iter}[/]")


def on_iteration_end(result: IterationResult) -> None:
    """Callback for iteration end."""
    if result.log_path:
        console.print(f"[dim]Log: {result.log_path.name}[/]")
    console.print(f"[dim]Duration: {result.duration:.1f}s | Exit: {result.exit_code}[/]")

    if result.signals:
        console.print(f"[green]Signals: {', '.join(result.signals)}[/]")


def on_phase_complete(phase: PhaseConfig) -> None:
    """Callback for phase completion."""
    console.print(f"\n[bold green]Phase '{phase.id}' complete[/]")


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
    async_mode: bool = typer.Option(
        False,
        "--async-mode",
        "-a",
        help="Use async orchestrator with health checks and status callbacks",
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

    exit_code = _run_async(orchestrator_config) if async_mode else _run_sync(orchestrator_config)

    # Report result
    if exit_code == 0:
        console.print("\n[bold green]Loop completed successfully[/]")
    elif exit_code == 1:
        console.print("\n[bold yellow]Max iterations/runtime reached[/]")
    elif exit_code == 4:
        console.print("\n[bold red]Too many consecutive errors[/]")
    elif exit_code == 5:
        console.print("\n[bold red]Health check abort: backend appears hung[/]")
    elif exit_code == 130:
        console.print("\n[bold yellow]Interrupted - state saved[/]")

    raise typer.Exit(exit_code)


@app.command()
def version() -> None:
    """Show version information."""
    console.print(f"ralph {__version__}")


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
  # max_consecutive_errors: 3      # Abort after N consecutive backend failures
  # health_check_interval_seconds: 30  # Async mode: health check frequency
  # health_timeout_multiplier: 2.0     # Async mode: unhealthy if no heartbeat for timeout * multiplier

# Available backends: claude, gemini, codex
backend:
  name: "claude"  # Options: claude | gemini | codex
  # Uncomment to override command or flags:
  # command: "claude"
  # flags: ["-p", "--dangerously-skip-permissions"]
  #
  # Backend defaults:
  #   claude: command=claude, flags=[-p, --dangerously-skip-permissions], mode=file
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


def _run_sync(config: OrchestratorConfig) -> int:
    """Run orchestrator in sync mode (default)."""
    backend = get_backend(
        config.backend_name,
        command=config.backend_command,
        flags=config.backend_flags,
        prompt_mode=config.backend_prompt_mode,
    )
    state_manager = FileStateManager(config.state_dir)

    orchestrator = Orchestrator(
        config=config,
        backend=backend,
        state_manager=state_manager,
        on_iteration_start=on_iteration_start,
        on_iteration_end=on_iteration_end,
        on_phase_complete=on_phase_complete,
    )

    phase = config.phases[0]
    print_banner(f"Ralph Loop - {phase.name or phase.id}")
    console.print(f"[dim]Backend: {backend.name}[/]")
    console.print(f"[dim]Prompt: {phase.prompt}[/]")
    console.print(f"[dim]Max iterations: {phase.max_iterations or config.max_iterations}[/]")

    return orchestrator.run()


def _run_async(config: OrchestratorConfig) -> int:
    """Run orchestrator in async mode with health checks."""
    import asyncio

    from ralph.adapters.backends import get_async_backend
    from ralph.app.async_orchestrator import AsyncOrchestrator
    from ralph.ports.status import LoopPhaseState, LoopStatus

    backend = get_async_backend(
        config.backend_name,
        command=config.backend_command,
        flags=config.backend_flags,
        prompt_mode=config.backend_prompt_mode,
    )
    state_manager = FileStateManager(config.state_dir)

    def on_status(status: LoopStatus) -> None:
        if status.state == LoopPhaseState.EXECUTING:
            console.print(
                f"\n[bold yellow]>>> Iteration {status.iteration} " f"[{status.phase}][/]"
            )
        elif status.state == LoopPhaseState.COMPLETED:
            console.print(f"[bold green]Completed: {status.phase}[/]")
        elif status.state == LoopPhaseState.ERROR:
            console.print(f"[bold red]Error: {status.output_preview}[/]")

    orchestrator = AsyncOrchestrator(
        config=config,
        backend=backend,
        state_manager=state_manager,
        on_status_change=on_status,
    )

    phase = config.phases[0]
    print_banner(f"Ralph Loop (async) - {phase.name or phase.id}")
    console.print(f"[dim]Backend: {backend.name} (async)[/]")
    console.print(f"[dim]Prompt: {phase.prompt}[/]")
    console.print(f"[dim]Max iterations: {phase.max_iterations or config.max_iterations}[/]")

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
