"""Tests for backend.output_format configuration."""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.adapters.config import YamlConfigLoader
from ralph.ports.config import ConfigError, OrchestratorConfig, PhaseConfig


class TestBackendOutputFormat:
    def test_default_output_format_is_text(self) -> None:
        """OrchestratorConfig defaults backend_output_format to 'text'."""
        config = OrchestratorConfig(
            phases=(PhaseConfig(id="test", prompt=Path("prompt.md")),),
            backend_name="claude",
        )
        assert config.backend_output_format == "text"

    def test_stream_json_parsed(self, tmp_path: Path) -> None:
        """YAML with backend.output_format: 'stream-json' is parsed correctly."""
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        config_file = tmp_path / "ralph.yaml"
        config_file.write_text(f"""
backend:
  name: claude
  output_format: stream-json

phases:
  - id: test
    prompt: "{prompt}"
""")
        loader = YamlConfigLoader()
        config = loader.load(config_file)
        assert config.backend_output_format == "stream-json"

    def test_invalid_output_format_raises(self, tmp_path: Path) -> None:
        """Invalid output_format raises ConfigError."""
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        config_file = tmp_path / "ralph.yaml"
        config_file.write_text(f"""
backend:
  name: claude
  output_format: invalid-format

phases:
  - id: test
    prompt: "{prompt}"
""")
        loader = YamlConfigLoader()
        with pytest.raises(ConfigError, match="output_format"):
            loader.load(config_file)

    def test_yaml_without_output_format_defaults(self, tmp_path: Path) -> None:
        """YAML without output_format defaults to 'text'."""
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        config_file = tmp_path / "ralph.yaml"
        config_file.write_text(f"""
backend:
  name: claude

phases:
  - id: test
    prompt: "{prompt}"
""")
        loader = YamlConfigLoader()
        config = loader.load(config_file)
        assert config.backend_output_format == "text"
