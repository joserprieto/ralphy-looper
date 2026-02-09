"""E2E test fixtures."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest


@pytest.fixture
def e2e_project(tmp_path: Path) -> Path:
    """Create a complete ralph project in tmp_path."""
    # Create directories
    for d in ["prompts", "state", "logs", "output"]:
        (tmp_path / d).mkdir()

    # Create prompt file
    prompt = tmp_path / "prompts" / "phase-01.md"
    prompt.write_text("# Test Phase\nDo the work.\n")

    return tmp_path


def _create_config(
    project_dir: Path,
    *,
    backend_command: str,
    max_iterations: int = 5,
    backend_timeout: int = 10,
    max_consecutive_errors: int = 3,
    num_phases: int = 1,
    extra_orchestrator: str = "",
) -> Path:
    """Create a ralph.yaml config file."""
    phases = ""
    for i in range(1, num_phases + 1):
        prompt_path = project_dir / "prompts" / f"phase-{i:02d}.md"
        if not prompt_path.exists():
            prompt_path.write_text(f"# Phase {i}\nDo phase {i} work.\n")
        phases += f"""
  - id: "phase-{i:02d}"
    name: "Phase {i}"
    prompt: "{prompt_path}"
    max_iterations: {max_iterations}
"""

    config_content = f"""
version: "1.0.0"

orchestrator:
  max_iterations: {max_iterations}
  iteration_delay_seconds: 0
  backend_timeout_seconds: {backend_timeout}
  max_consecutive_errors: {max_consecutive_errors}
  health_check_interval_seconds: 99999
  {extra_orchestrator}

backend:
  name: "claude"
  command: "{backend_command}"
  flags: []

paths:
  state_dir: "{project_dir / "state"}"
  logs_dir: "{project_dir / "logs"}"
  output_dir: "{project_dir / "output"}"

phases:
{phases}
"""
    config_file = project_dir / "ralph.yaml"
    config_file.write_text(config_content)
    return config_file


def _run_ralph_cli(*args: str, timeout: int = 30) -> tuple[str, int]:
    """Run ralph CLI as subprocess and return (output, exit_code)."""
    result = subprocess.run(
        [sys.executable, "-m", "ralph", *args],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return result.stdout + result.stderr, result.returncode


MOCK_DIR = Path(__file__).parent / "mock_backends"
