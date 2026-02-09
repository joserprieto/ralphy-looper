"""
Tests for YAML loader relative path resolution (M9).

TDD: These tests verify that state_dir, logs_dir, and output_dir
are resolved relative to the config file directory, not CWD.
"""

from __future__ import annotations

from pathlib import Path

from ralph.adapters.config.yaml_loader import YamlConfigLoader


class TestYamlRelativePaths:
    def test_relative_paths_resolved_from_config_dir(self, tmp_path: Path) -> None:
        """Relative paths should be resolved from config file's parent directory."""
        config_dir = tmp_path / "project"
        config_dir.mkdir()

        prompt_dir = config_dir / "prompts"
        prompt_dir.mkdir()
        prompt = prompt_dir / "phase-01.md"
        prompt.write_text("test prompt")

        config_file = config_dir / "ralph.yaml"
        config_file.write_text(
            """
backend:
  name: claude

paths:
  state_dir: "my-state"
  logs_dir: "my-logs"
  output_dir: "my-output"

phases:
  - id: "phase-01"
    prompt: "prompts/phase-01.md"
"""
        )

        loader = YamlConfigLoader()
        config = loader.load(config_file)

        assert config.state_dir == config_dir / "my-state"
        assert config.logs_dir == config_dir / "my-logs"
        assert config.output_dir == config_dir / "my-output"

    def test_absolute_paths_not_modified(self, tmp_path: Path) -> None:
        """Absolute paths should be kept as-is."""
        config_dir = tmp_path / "project"
        config_dir.mkdir()

        prompt_dir = config_dir / "prompts"
        prompt_dir.mkdir()
        prompt = prompt_dir / "phase-01.md"
        prompt.write_text("test prompt")

        config_file = config_dir / "ralph.yaml"
        config_file.write_text(
            """
backend:
  name: claude

paths:
  state_dir: "/absolute/state"
  logs_dir: "/absolute/logs"
  output_dir: "/absolute/output"

phases:
  - id: "phase-01"
    prompt: "prompts/phase-01.md"
"""
        )

        loader = YamlConfigLoader()
        config = loader.load(config_file)

        assert config.state_dir == Path("/absolute/state")
        assert config.logs_dir == Path("/absolute/logs")
        assert config.output_dir == Path("/absolute/output")
