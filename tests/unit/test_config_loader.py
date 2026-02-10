"""
Unit tests for YAML configuration loading.

Tests the ACL layer that translates YAML to internal config types.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.adapters.config import YamlConfigLoader
from ralph.ports.config import ConfigError


class TestYamlConfigLoader:
    """Tests for YamlConfigLoader."""

    def test_load_minimal_config(self, tmp_path: Path) -> None:
        """Load minimal valid configuration."""
        config_file = tmp_path / "ralph.yaml"
        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("# Prompt")

        config_file.write_text(
            f"""
version: "1.0.0"

backend:
  name: "claude"

phases:
  - id: "main"
    prompt: "{prompt_file}"
"""
        )

        loader = YamlConfigLoader()
        config = loader.load(config_file)

        assert config.backend_name == "claude"
        assert len(config.phases) == 1
        assert config.phases[0].id == "main"

    def test_load_full_config(self, tmp_path: Path) -> None:
        """Load configuration with all options."""
        config_file = tmp_path / "ralph.yaml"
        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("# Prompt")

        config_file.write_text(
            f"""
version: "1.0.0"

orchestrator:
  max_iterations: 100
  max_runtime_minutes: 120
  iteration_delay_seconds: 5
  completion_signal: "DONE"
  phase_completion_signal: "NEXT"

backend:
  name: "gemini"
  command: "gemini-cli"
  flags: ["--auto", "--quiet"]
  prompt_mode: "stdin"
  timeout_seconds: 300

paths:
  state_dir: "my_state"
  logs_dir: "my_logs"
  output_dir: "my_output"

phases:
  - id: "phase-1"
    name: "First Phase"
    prompt: "{prompt_file}"
    max_iterations: 10
"""
        )

        loader = YamlConfigLoader()
        config = loader.load(config_file)

        assert config.max_iterations == 100
        assert config.max_runtime_minutes == 120
        assert config.completion_signal == "DONE"
        assert config.backend_name == "gemini"
        assert config.backend_command == "gemini-cli"
        assert config.backend_flags == ("--auto", "--quiet")
        assert config.backend_prompt_mode == "stdin"
        assert config.state_dir == tmp_path / "my_state"
        assert config.logs_dir == tmp_path / "my_logs"
        assert config.output_dir == tmp_path / "my_output"
        assert config.phases[0].max_iterations == 10

    def test_file_not_found(self, tmp_path: Path) -> None:
        """Raise ConfigError when file doesn't exist."""
        loader = YamlConfigLoader()

        with pytest.raises(ConfigError, match="not found"):
            loader.load(tmp_path / "nonexistent.yaml")

    def test_invalid_yaml(self, tmp_path: Path) -> None:
        """Raise ConfigError for invalid YAML."""
        config_file = tmp_path / "ralph.yaml"
        config_file.write_text("invalid: yaml: syntax:")

        loader = YamlConfigLoader()

        with pytest.raises(ConfigError, match="Invalid YAML"):
            loader.load(config_file)

    def test_missing_backend(self, tmp_path: Path) -> None:
        """Raise ConfigError when backend is missing."""
        config_file = tmp_path / "ralph.yaml"
        config_file.write_text(
            """
version: "1.0.0"

phases:
  - id: "main"
    prompt: "prompt.md"
"""
        )

        loader = YamlConfigLoader()

        with pytest.raises(ConfigError, match="backend.name or backend.command"):
            loader.load(config_file)

    def test_missing_phases(self, tmp_path: Path) -> None:
        """Raise ConfigError when phases are missing."""
        config_file = tmp_path / "ralph.yaml"
        config_file.write_text(
            """
version: "1.0.0"

backend:
  name: "claude"
"""
        )

        loader = YamlConfigLoader()

        with pytest.raises(ConfigError, match="At least one phase"):
            loader.load(config_file)

    def test_phase_missing_id(self, tmp_path: Path) -> None:
        """Raise ConfigError when phase is missing id."""
        config_file = tmp_path / "ralph.yaml"
        config_file.write_text(
            """
version: "1.0.0"

backend:
  name: "claude"

phases:
  - prompt: "prompt.md"
"""
        )

        loader = YamlConfigLoader()

        with pytest.raises(ConfigError, match="phases\\[0\\].id is required"):
            loader.load(config_file)

    def test_relative_prompt_path(self, tmp_path: Path) -> None:
        """Relative prompt paths are resolved relative to config file."""
        subdir = tmp_path / "config"
        subdir.mkdir()

        config_file = subdir / "ralph.yaml"
        prompt_file = subdir / "prompts" / "main.md"
        prompt_file.parent.mkdir()
        prompt_file.write_text("# Prompt")

        config_file.write_text(
            """
version: "1.0.0"

backend:
  name: "claude"

phases:
  - id: "main"
    prompt: "prompts/main.md"
"""
        )

        loader = YamlConfigLoader()
        config = loader.load(config_file)

        # Prompt path should be absolute, relative to config location
        assert config.phases[0].prompt.is_absolute()
        assert config.phases[0].prompt == prompt_file

    def test_defaults_applied(self, tmp_path: Path) -> None:
        """Default values are applied when not specified."""
        config_file = tmp_path / "ralph.yaml"
        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("# Prompt")

        config_file.write_text(
            f"""
version: "1.0.0"

backend:
  name: "claude"

phases:
  - id: "main"
    prompt: "{prompt_file}"
"""
        )

        loader = YamlConfigLoader()
        config = loader.load(config_file)

        # Check defaults
        assert config.max_iterations == 50
        assert config.max_runtime_minutes == 60
        assert config.iteration_delay_seconds == 2
        assert config.completion_signal == "LOOP_COMPLETE"
        assert config.phase_completion_signal == "PHASE_COMPLETE"
        assert config.backend_timeout_seconds == 600
        assert config.state_dir == tmp_path / "state"
        assert config.logs_dir == tmp_path / "logs"

    def test_config_loads_max_consecutive_errors_from_yaml(self, tmp_path: Path) -> None:
        """YAML orchestrator.max_consecutive_errors flows to OrchestratorConfig."""
        config_file = tmp_path / "ralph.yaml"
        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("# Prompt")

        config_file.write_text(
            f"""
version: "1.0.0"

orchestrator:
  max_consecutive_errors: 5
  health_check_interval_seconds: 15
  health_timeout_multiplier: 3.0

backend:
  name: "claude"

phases:
  - id: "main"
    prompt: "{prompt_file}"
"""
        )

        loader = YamlConfigLoader()
        config = loader.load(config_file)

        assert config.max_consecutive_errors == 5
        assert config.health_check_interval_seconds == 15
        assert config.health_timeout_multiplier == 3.0

    def test_config_defaults_for_new_fields(self, tmp_path: Path) -> None:
        """New resilience fields have correct defaults when not in YAML."""
        config_file = tmp_path / "ralph.yaml"
        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("# Prompt")

        config_file.write_text(
            f"""
version: "1.0.0"

backend:
  name: "claude"

phases:
  - id: "main"
    prompt: "{prompt_file}"
"""
        )

        loader = YamlConfigLoader()
        config = loader.load(config_file)

        assert config.max_consecutive_errors == 3
        assert config.health_check_interval_seconds == 30
        assert config.health_timeout_multiplier == 2.0

    def test_prompt_mode_defaults_to_none(self, tmp_path: Path) -> None:
        """prompt_mode defaults to None so get_backend uses per-backend default."""
        config_file = tmp_path / "ralph.yaml"
        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("# Prompt")

        config_file.write_text(
            f"""
version: "1.0.0"

backend:
  name: "claude"

phases:
  - id: "main"
    prompt: "{prompt_file}"
"""
        )

        loader = YamlConfigLoader()
        config = loader.load(config_file)

        assert config.backend_prompt_mode is None
