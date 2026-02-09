"""Unit tests for verification fields in PhaseConfig, OrchestratorConfig, and YAML loader."""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.adapters.config.yaml_loader import YamlConfigLoader
from ralph.ports.config import ConfigError, PhaseConfig
from tests.mothers.config_mother import ConfigMother


class TestPhaseConfigVerificationFields:
    """Tests for verification fields on PhaseConfig."""

    def test_defaults_preserve_backward_compat(self) -> None:
        """Existing configs without verification fields still work."""
        phase = ConfigMother.phase()
        assert phase.verify is None
        assert phase.verification_backends is None
        assert phase.verification_prompt is None
        assert phase.verification_consensus is None
        assert phase.min_pass is None

    def test_verify_none_is_sentinel(self) -> None:
        """verify=None means 'inherit from global'."""
        phase = PhaseConfig(
            id="p1",
            prompt=Path("/tmp/test.md"),
            verify=None,
        )
        assert phase.verify is None

    def test_verify_explicit_false(self) -> None:
        """verify=False disables verification for this phase."""
        phase = PhaseConfig(
            id="p1",
            prompt=Path("/tmp/test.md"),
            verify=False,
        )
        assert phase.verify is False

    def test_verification_backends_tuple(self) -> None:
        """verification_backends is a tuple of backend names."""
        phase = PhaseConfig(
            id="p1",
            prompt=Path("/tmp/test.md"),
            verification_backends=("claude", "gemini"),
        )
        assert phase.verification_backends == ("claude", "gemini")

    def test_verification_prompt_path(self) -> None:
        """verification_prompt accepts a Path."""
        phase = PhaseConfig(
            id="p1",
            prompt=Path("/tmp/test.md"),
            verification_prompt=Path("/tmp/verify.md"),
        )
        assert phase.verification_prompt == Path("/tmp/verify.md")


class TestOrchestratorConfigVerificationFields:
    """Tests for verification fields on OrchestratorConfig."""

    def test_defaults_preserve_backward_compat(self) -> None:
        """Existing configs without verification fields still work."""
        config = ConfigMother.config()
        assert config.verify_phases is False
        assert config.verification_backends == ()
        assert config.verification_consensus == "all"
        assert config.on_verification_failure == "retry"
        assert config.max_verification_retries == 2

    def test_verification_enabled(self) -> None:
        """Config with verification enabled."""
        config = ConfigMother.config(
            verify_phases=True,
            verification_backends=("claude",),
            verification_consensus="majority",
            on_verification_failure="abort",
            max_verification_retries=3,
        )
        assert config.verify_phases is True
        assert config.verification_backends == ("claude",)
        assert config.verification_consensus == "majority"
        assert config.on_verification_failure == "abort"
        assert config.max_verification_retries == 3

    def test_frozen_dataclass(self) -> None:
        """OrchestratorConfig remains frozen with new fields."""
        config = ConfigMother.config(verify_phases=True)
        with __import__("pytest").raises(AttributeError):
            config.verify_phases = False  # type: ignore[misc]


class TestYamlLoaderVerification:
    """Tests for YAML loader parsing of verification fields."""

    def test_yaml_without_verification_backward_compat(self, tmp_path: Path) -> None:
        """YAML without verification fields loads with defaults."""
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        config_file = tmp_path / "ralph.yaml"
        config_file.write_text(f"""
backend:
  name: claude
phases:
  - id: phase-01
    prompt: "{prompt}"
""")
        config = YamlConfigLoader().load(config_file)
        assert config.verify_phases is False
        assert config.verification_backends == ()
        assert config.verification_consensus == "all"
        assert config.on_verification_failure == "retry"
        assert config.max_verification_retries == 2

    def test_yaml_with_all_verification_fields(self, tmp_path: Path) -> None:
        """YAML with all verification fields parses correctly."""
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        verify_prompt = tmp_path / "verify.md"
        verify_prompt.write_text("# Verify")
        config_file = tmp_path / "ralph.yaml"
        config_file.write_text(f"""
backend:
  name: claude
orchestrator:
  verify_phases: true
  verification_backends: [claude, gemini]
  verification_consensus: majority
  on_verification_failure: abort
  max_verification_retries: 3
phases:
  - id: phase-01
    prompt: "{prompt}"
    verify: true
    verification_backends: [claude]
    verification_prompt: "{verify_prompt}"
    verification_consensus: any
    min_pass: 1
""")
        config = YamlConfigLoader().load(config_file)
        assert config.verify_phases is True
        assert config.verification_backends == ("claude", "gemini")
        assert config.verification_consensus == "majority"
        assert config.on_verification_failure == "abort"
        assert config.max_verification_retries == 3

        phase = config.phases[0]
        assert phase.verify is True
        assert phase.verification_backends == ("claude",)
        assert phase.verification_prompt == verify_prompt
        assert phase.verification_consensus == "any"
        assert phase.min_pass == 1

    def test_invalid_on_verification_failure(self, tmp_path: Path) -> None:
        """Invalid on_verification_failure value raises ConfigError."""
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        config_file = tmp_path / "ralph.yaml"
        config_file.write_text(f"""
backend:
  name: claude
orchestrator:
  on_verification_failure: explode
phases:
  - id: phase-01
    prompt: "{prompt}"
""")
        with pytest.raises(ConfigError, match="on_verification_failure"):
            YamlConfigLoader().load(config_file)

    def test_invalid_verification_consensus(self, tmp_path: Path) -> None:
        """Invalid verification_consensus value raises ConfigError."""
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        config_file = tmp_path / "ralph.yaml"
        config_file.write_text(f"""
backend:
  name: claude
orchestrator:
  verification_consensus: unanimous
phases:
  - id: phase-01
    prompt: "{prompt}"
""")
        with pytest.raises(ConfigError, match="verification_consensus"):
            YamlConfigLoader().load(config_file)

    def test_verification_prompt_relative_path(self, tmp_path: Path) -> None:
        """verification_prompt resolves relative to config file."""
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        verify = tmp_path / "verify.md"
        verify.write_text("# Verify")
        config_file = tmp_path / "ralph.yaml"
        config_file.write_text(f"""
backend:
  name: claude
phases:
  - id: phase-01
    prompt: "{prompt}"
    verification_prompt: "verify.md"
""")
        config = YamlConfigLoader().load(config_file)
        assert config.phases[0].verification_prompt == tmp_path / "verify.md"

    def test_per_phase_verify_false(self, tmp_path: Path) -> None:
        """Per-phase verify=false explicitly disables verification."""
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        config_file = tmp_path / "ralph.yaml"
        config_file.write_text(f"""
backend:
  name: claude
orchestrator:
  verify_phases: true
phases:
  - id: phase-01
    prompt: "{prompt}"
    verify: false
""")
        config = YamlConfigLoader().load(config_file)
        assert config.verify_phases is True
        assert config.phases[0].verify is False
