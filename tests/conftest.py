"""
Pytest fixtures for Ralph tests.

Provides reusable test fixtures for mocking backends, state, and config.
"""

from __future__ import annotations

from pathlib import Path
from typing import Generator

import pytest


@pytest.fixture
def tmp_state_dir(tmp_path: Path) -> Path:
    """Create a temporary state directory."""
    state_dir = tmp_path / "state"
    state_dir.mkdir()
    return state_dir


@pytest.fixture
def tmp_logs_dir(tmp_path: Path) -> Path:
    """Create a temporary logs directory."""
    logs_dir = tmp_path / "logs"
    logs_dir.mkdir()
    return logs_dir


@pytest.fixture
def sample_prompt(tmp_path: Path) -> Path:
    """Create a sample prompt file."""
    prompt = tmp_path / "prompt.md"
    prompt.write_text("# Test Prompt\n\nDo something.\n")
    return prompt


@pytest.fixture
def sample_config_yaml(tmp_path: Path, sample_prompt: Path) -> Path:
    """Create a sample YAML configuration file."""
    config = tmp_path / "ralph.yaml"
    config.write_text(f"""
version: "1.0.0"

backend:
  name: "claude"
  command: "echo"  # Use echo for testing
  flags: ["-n", "PHASE_COMPLETE"]

phases:
  - id: "test-phase"
    name: "Test Phase"
    prompt: "{sample_prompt}"
    max_iterations: 3
""")
    return config
