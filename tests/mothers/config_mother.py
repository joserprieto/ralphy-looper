"""
ConfigMother — Factory for OrchestratorConfig and PhaseConfig test objects.

Uses Faker to generate unique defaults, avoiding hidden coupling to hardcoded values.
Explicit parameters always override Faker-generated defaults.
"""

from __future__ import annotations

from pathlib import Path

from faker import Faker

from ralph.ports.config import OrchestratorConfig, PhaseConfig

_fake = Faker()


class ConfigMother:
    """Factory methods for configuration test objects."""

    @staticmethod
    def phase(
        *,
        id: str | None = None,
        prompt: Path | None = None,
        name: str | None = None,
        max_iterations: int | None = None,
        verify: bool | None = None,
        verification_backends: tuple[str, ...] | None = None,
        verification_prompt: Path | None = None,
        verification_consensus: str | None = None,
        min_pass: int | None = None,
    ) -> PhaseConfig:
        """Create a PhaseConfig with Faker-generated defaults."""
        return PhaseConfig(
            id=id or f"phase-{_fake.slug()}",
            prompt=prompt or Path(f"/tmp/{_fake.file_name(extension='md')}"),
            name=name if name is not None else _fake.sentence(nb_words=3).rstrip("."),
            max_iterations=max_iterations,
            verify=verify,
            verification_backends=verification_backends,
            verification_prompt=verification_prompt,
            verification_consensus=verification_consensus,
            min_pass=min_pass,
        )

    @staticmethod
    def config(
        *,
        phases: tuple[PhaseConfig, ...] | None = None,
        backend_name: str = "echo",
        max_iterations: int = 5,
        max_runtime_minutes: int = 1,
        iteration_delay_seconds: int = 0,
        completion_signal: str = "LOOP_COMPLETE",
        phase_completion_signal: str = "PHASE_COMPLETE",
        backend_command: str | None = "echo",
        backend_flags: tuple[str, ...] | None = None,
        backend_prompt_mode: str | None = "file",
        backend_timeout_seconds: int = 10,
        max_consecutive_errors: int = 3,
        health_check_interval_seconds: int = 30,
        health_timeout_multiplier: float = 2.0,
        max_log_files: int = 100,
        retry_base_delay_seconds: float = 1.0,
        retry_max_delay_seconds: float = 60.0,
        state_dir: Path | None = None,
        logs_dir: Path | None = None,
        output_dir: Path | None = None,
        verify_phases: bool = False,
        verification_backends: tuple[str, ...] = (),
        verification_consensus: str = "all",
        on_verification_failure: str = "retry",
        max_verification_retries: int = 2,
    ) -> OrchestratorConfig:
        """Create an OrchestratorConfig with Faker-generated path defaults."""
        uid = _fake.uuid4()[:8]
        return OrchestratorConfig(
            phases=phases or (ConfigMother.phase(),),
            backend_name=backend_name,
            max_iterations=max_iterations,
            max_runtime_minutes=max_runtime_minutes,
            iteration_delay_seconds=iteration_delay_seconds,
            completion_signal=completion_signal,
            phase_completion_signal=phase_completion_signal,
            backend_command=backend_command,
            backend_flags=backend_flags,
            backend_prompt_mode=backend_prompt_mode,
            backend_timeout_seconds=backend_timeout_seconds,
            max_consecutive_errors=max_consecutive_errors,
            health_check_interval_seconds=health_check_interval_seconds,
            health_timeout_multiplier=health_timeout_multiplier,
            max_log_files=max_log_files,
            retry_base_delay_seconds=retry_base_delay_seconds,
            retry_max_delay_seconds=retry_max_delay_seconds,
            state_dir=state_dir or Path(f"/tmp/test-state-{uid}"),
            logs_dir=logs_dir or Path(f"/tmp/test-logs-{uid}"),
            output_dir=output_dir or Path(f"/tmp/test-output-{uid}"),
            verify_phases=verify_phases,
            verification_backends=verification_backends,
            verification_consensus=verification_consensus,
            on_verification_failure=on_verification_failure,
            max_verification_retries=max_verification_retries,
        )

    @staticmethod
    def multi_phase_config(
        *,
        num_phases: int = 2,
        **kwargs: object,
    ) -> OrchestratorConfig:
        """Create config with multiple phases."""
        phases = tuple(
            ConfigMother.phase(id=f"phase-{i:02d}", name=f"Phase {i}")
            for i in range(1, num_phases + 1)
        )
        return ConfigMother.config(phases=phases, **kwargs)  # type: ignore[arg-type]
