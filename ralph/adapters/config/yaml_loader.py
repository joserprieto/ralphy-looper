"""
YAML configuration loader - ACL for external YAML config.

This adapter translates the external YAML configuration format
into the internal OrchestratorConfig type. It acts as an
Anti-Corruption Layer (ACL), isolating the application from
external format changes.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from ralph.ports.config import ConfigError, OrchestratorConfig, PhaseConfig

# Default configuration values
DEFAULT_ORCHESTRATOR = {
    "max_iterations": 50,
    "max_runtime_minutes": 60,
    "iteration_delay_seconds": 2,
    "completion_signal": "LOOP_COMPLETE",
    "phase_completion_signal": "PHASE_COMPLETE",
    "max_consecutive_errors": 3,
    "health_check_interval_seconds": 30,
    "health_timeout_multiplier": 2.0,
    "max_log_files": 100,
    "retry_base_delay_seconds": 1.0,
    "retry_max_delay_seconds": 60.0,
    "verify_phases": False,
    "verification_backends": [],
    "verification_consensus": "all",
    "on_verification_failure": "retry",
    "max_verification_retries": 2,
}

_VALID_CONSENSUS = {"all", "majority", "any"}
_VALID_FAILURE_ACTION = {"retry", "abort"}

DEFAULT_BACKEND = {
    "prompt_mode": None,  # None = use per-backend default from registry
    "timeout_seconds": 600,
    "output_format": "text",
}

_VALID_OUTPUT_FORMAT = {"text", "stream-json"}

DEFAULT_PATHS = {
    "state_dir": "state",
    "logs_dir": "logs",
    "output_dir": "output",
}


class YamlConfigLoader:
    """
    YAML configuration loader implementing ConfigPort.

    Acts as ACL: translates external YAML structure to internal types.
    This isolates the rest of the code from YAML format changes.
    """

    def load(self, path: Path) -> OrchestratorConfig:
        """
        Load and validate configuration from a YAML file.

        Args:
            path: Path to the YAML configuration file.

        Returns:
            Validated OrchestratorConfig instance.

        Raises:
            ConfigError: If file is missing, invalid YAML, or validation fails.
        """
        if not path.exists():
            raise ConfigError(f"Configuration file not found: {path}")

        try:
            raw = yaml.safe_load(path.read_text()) or {}
        except yaml.YAMLError as e:
            raise ConfigError(f"Invalid YAML in {path}: {e}") from e

        return self._translate(raw, path.parent)

    def _translate(self, raw: dict[str, Any], base_path: Path) -> OrchestratorConfig:
        """
        Translate raw YAML dict to internal config type.

        This is the core ACL logic - maps external format to internal.
        """
        errors = self._validate(raw)
        if errors:
            raise ConfigError("Configuration validation failed:\n  " + "\n  ".join(errors))

        # Extract sections with defaults
        orch = {**DEFAULT_ORCHESTRATOR, **raw.get("orchestrator", {})}
        backend = {**DEFAULT_BACKEND, **raw.get("backend", {})}
        paths = {**DEFAULT_PATHS, **raw.get("paths", {})}

        # Translate phases
        phases = tuple(self._translate_phase(p, base_path) for p in raw.get("phases", []))

        # Build internal config
        verification_backends_raw = orch.get("verification_backends", [])
        return OrchestratorConfig(
            phases=phases,
            backend_name=backend.get("name", "claude"),
            max_iterations=orch["max_iterations"],
            max_runtime_minutes=orch["max_runtime_minutes"],
            iteration_delay_seconds=orch["iteration_delay_seconds"],
            completion_signal=orch["completion_signal"],
            phase_completion_signal=orch["phase_completion_signal"],
            backend_command=backend.get("command"),
            backend_flags=tuple(backend["flags"]) if "flags" in backend else None,
            backend_prompt_mode=backend["prompt_mode"],
            backend_output_format=backend["output_format"],
            backend_timeout_seconds=backend["timeout_seconds"],
            max_consecutive_errors=orch["max_consecutive_errors"],
            health_check_interval_seconds=orch["health_check_interval_seconds"],
            health_timeout_multiplier=orch["health_timeout_multiplier"],
            max_log_files=orch["max_log_files"],
            retry_base_delay_seconds=orch["retry_base_delay_seconds"],
            retry_max_delay_seconds=orch["retry_max_delay_seconds"],
            state_dir=self._resolve_path(paths["state_dir"], base_path),
            logs_dir=self._resolve_path(paths["logs_dir"], base_path),
            output_dir=self._resolve_path(paths["output_dir"], base_path),
            verify_phases=bool(orch.get("verify_phases", False)),
            verification_backends=tuple(verification_backends_raw),
            verification_consensus=orch["verification_consensus"],
            on_verification_failure=orch["on_verification_failure"],
            max_verification_retries=int(orch.get("max_verification_retries", 2)),
        )

    def _translate_phase(self, raw_phase: dict[str, Any], base_path: Path) -> PhaseConfig:
        """Translate a single phase from YAML to PhaseConfig."""
        prompt_path = Path(raw_phase["prompt"])

        # Make relative paths relative to config file location
        if not prompt_path.is_absolute():
            prompt_path = base_path / prompt_path

        # Verification prompt path resolution
        verification_prompt: Path | None = None
        if "verification_prompt" in raw_phase:
            vp = Path(raw_phase["verification_prompt"])
            verification_prompt = vp if vp.is_absolute() else base_path / vp

        # Verification backends
        vb_raw = raw_phase.get("verification_backends")
        verification_backends = tuple(vb_raw) if vb_raw is not None else None

        return PhaseConfig(
            id=raw_phase["id"],
            prompt=prompt_path,
            name=raw_phase.get("name"),
            max_iterations=raw_phase.get("max_iterations"),
            verify=raw_phase.get("verify"),
            verification_backends=verification_backends,
            verification_prompt=verification_prompt,
            verification_consensus=raw_phase.get("verification_consensus"),
            min_pass=raw_phase.get("min_pass"),
        )

    @staticmethod
    def _resolve_path(path_str: str, base_path: Path) -> Path:
        """Resolve a path relative to base_path, or return as-is if absolute."""
        p = Path(path_str)
        return p if p.is_absolute() else base_path / p

    def _validate(self, raw: dict[str, Any]) -> list[str]:
        """
        Validate raw configuration.

        Returns:
            List of validation error messages (empty if valid).
        """
        errors: list[str] = []

        # Backend must have name or command
        backend = raw.get("backend", {})
        if not backend.get("name") and not backend.get("command"):
            errors.append("backend.name or backend.command is required")

        output_format = backend.get("output_format")
        if output_format is not None and output_format not in _VALID_OUTPUT_FORMAT:
            errors.append(
                f"backend.output_format must be 'text' or 'stream-json', got '{output_format}'"
            )

        # Phases must exist
        phases = raw.get("phases", [])
        if not phases:
            errors.append("At least one phase is required")

        # Each phase must have id and prompt
        for i, phase in enumerate(phases):
            if not phase.get("id"):
                errors.append(f"phases[{i}].id is required")
            if not phase.get("prompt"):
                errors.append(f"phases[{i}].prompt is required")

        # Verification settings validation
        orch = raw.get("orchestrator", {})
        failure_action = orch.get("on_verification_failure")
        if failure_action is not None and failure_action not in _VALID_FAILURE_ACTION:
            errors.append(
                f"on_verification_failure must be 'retry' or 'abort', got '{failure_action}'"
            )

        consensus = orch.get("verification_consensus")
        if consensus is not None and consensus not in _VALID_CONSENSUS:
            errors.append(
                f"verification_consensus must be 'all', 'majority', or 'any', got '{consensus}'"
            )

        # Per-phase verification validation
        for i, phase in enumerate(phases):
            pc = phase.get("verification_consensus")
            if pc is not None and pc not in _VALID_CONSENSUS:
                errors.append(
                    f"phases[{i}].verification_consensus must be 'all', 'majority', "
                    f"or 'any', got '{pc}'"
                )

        return errors
