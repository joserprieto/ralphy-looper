"""
Config port - Contract and types for configuration.

This module defines:
- Internal configuration types (PhaseConfig, OrchestratorConfig)
- Protocol for loading configuration from external sources

The ACL pattern is implemented in adapters that translate
external formats (YAML, TOML) to these internal types.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class PhaseConfig:
    """
    Configuration for a single orchestration phase.

    Immutable to ensure configuration doesn't change during execution.
    """

    id: str
    """Unique identifier for the phase (e.g., 'phase-01')."""

    prompt: Path
    """Path to the prompt file for this phase."""

    name: str | None = None
    """Human-readable name for display purposes."""

    max_iterations: int | None = None
    """Per-phase iteration limit (overrides global)."""


@dataclass(frozen=True)
class OrchestratorConfig:
    """
    Complete orchestrator configuration.

    This is the internal representation of configuration.
    Adapters translate external formats to this structure (ACL pattern).
    """

    # Required
    phases: tuple[PhaseConfig, ...]
    """Ordered list of phases to execute."""

    backend_name: str
    """Name of the backend to use (e.g., 'claude', 'gemini')."""

    # Orchestrator settings with defaults
    max_iterations: int = 50
    """Default maximum iterations per phase."""

    max_runtime_minutes: int = 60
    """Maximum runtime per phase in minutes."""

    iteration_delay_seconds: int = 2
    """Delay between iterations in seconds."""

    completion_signal: str = "LOOP_COMPLETE"
    """Signal string that indicates loop completion."""

    phase_completion_signal: str = "PHASE_COMPLETE"
    """Signal string that indicates phase completion."""

    # Backend settings
    backend_command: str | None = None
    """Override command for the backend executable."""

    backend_flags: tuple[str, ...] | None = None
    """Command-line flags for the backend. None = use defaults, () = no flags."""

    backend_prompt_mode: str = "file"
    """How to pass prompt: 'file' (as argument) or 'stdin'."""

    backend_timeout_seconds: int = 600
    """Per-iteration timeout in seconds."""

    # Resilience settings
    max_consecutive_errors: int = 3
    """Abort after N consecutive backend failures."""

    health_check_interval_seconds: int = 30
    """Async mode: health check frequency in seconds."""

    health_timeout_multiplier: float = 2.0
    """Async mode: unhealthy if no heartbeat for timeout * multiplier."""

    # Log rotation
    max_log_files: int = 100
    """Maximum number of log files to keep. 0 = unlimited."""

    # Retry backoff
    retry_base_delay_seconds: float = 1.0
    """Base delay for exponential backoff on error (seconds)."""

    retry_max_delay_seconds: float = 60.0
    """Maximum delay for exponential backoff (seconds)."""

    # Paths
    state_dir: Path = field(default_factory=lambda: Path("state"))
    """Directory for state persistence."""

    logs_dir: Path = field(default_factory=lambda: Path("logs"))
    """Directory for iteration logs."""

    output_dir: Path = field(default_factory=lambda: Path("output"))
    """Directory for generated outputs."""


class ConfigPort(Protocol):
    """
    Contract for configuration loading.

    Implementations act as ACL (Anti-Corruption Layer),
    translating external configuration formats to internal types.
    """

    def load(self, path: Path) -> OrchestratorConfig:
        """
        Load and validate configuration from a file.

        Args:
            path: Path to the configuration file.

        Returns:
            Validated OrchestratorConfig instance.

        Raises:
            ConfigError: If file is missing, invalid, or fails validation.
        """
        ...


class ConfigError(Exception):
    """Configuration loading or validation failed."""

    pass
