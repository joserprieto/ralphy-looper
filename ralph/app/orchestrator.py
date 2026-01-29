"""
Orchestrator - Core loop logic for Ralph.

This is the heart of the orchestrator. It depends ONLY on ports,
never on concrete implementations. Adapters are injected via
the constructor.
"""

from __future__ import annotations

import signal
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from ralph.ports.backend import BackendPort
from ralph.ports.config import OrchestratorConfig, PhaseConfig
from ralph.ports.state import LoopState, StatePort


@dataclass
class IterationResult:
    """Result of a single iteration."""

    output: str
    exit_code: int
    duration: float
    signals: list[str]
    log_path: Path | None = None


class Orchestrator:
    """
    Core Ralph Loop orchestrator.

    Executes phases sequentially, running iterations until
    completion signals are detected or limits are reached.

    Dependencies are injected via constructor (Dependency Inversion).
    """

    def __init__(
        self,
        config: OrchestratorConfig,
        backend: BackendPort,
        state_manager: StatePort,
        *,
        on_iteration_start: Callable[[int, int, PhaseConfig], None] | None = None,
        on_iteration_end: Callable[[IterationResult], None] | None = None,
        on_phase_complete: Callable[[PhaseConfig], None] | None = None,
    ) -> None:
        """
        Initialize orchestrator with dependencies.

        Args:
            config: Validated orchestrator configuration.
            backend: Backend for executing LLM commands.
            state_manager: State persistence handler.
            on_iteration_start: Optional callback before each iteration.
            on_iteration_end: Optional callback after each iteration.
            on_phase_complete: Optional callback when a phase completes.
        """
        self._config = config
        self._backend = backend
        self._state_manager = state_manager
        self._on_iteration_start = on_iteration_start
        self._on_iteration_end = on_iteration_end
        self._on_phase_complete = on_phase_complete

        self._shutdown_requested = False
        self._state: LoopState | None = None

    def run(self) -> int:
        """
        Execute the orchestration loop.

        Returns:
            Exit code:
                0 - Success (LOOP_COMPLETE signal)
                1 - Max iterations/runtime reached
                4 - Too many consecutive errors
                130 - User interrupt (SIGINT)
        """
        self._setup_signal_handlers()
        self._state = self._state_manager.load()

        # Validate phase index
        if self._state.phase_index >= len(self._config.phases):
            # All phases complete, start over
            self._state = LoopState(phase_index=0, iteration=1)
            self._state_manager.save(self._state)

        start_time = time.time()

        while self._state.phase_index < len(self._config.phases):
            if self._shutdown_requested:
                self._state_manager.save(self._state)
                return 130

            result = self._run_phase(self._state.phase_index, start_time)
            if result != 0:
                return result

            # Move to next phase
            self._state = LoopState(
                phase_index=self._state.phase_index + 1,
                iteration=1,
            )
            self._state_manager.save(self._state)

        return 0  # All phases complete

    def run_dry(self) -> list[str]:
        """
        Validate configuration without executing.

        Returns:
            List of validation errors (empty if valid).
        """
        errors: list[str] = []

        for phase in self._config.phases:
            if not phase.prompt.exists():
                errors.append(f"Phase {phase.id}: Prompt file not found: {phase.prompt}")

        return errors

    def _run_phase(self, phase_index: int, start_time: float) -> int:
        """Run a single phase. Returns exit code or 0 to continue."""
        phase = self._config.phases[phase_index]
        max_iter = phase.max_iterations or self._config.max_iterations
        timeout = self._config.backend_timeout_seconds

        while self._state is not None and self._state.iteration <= max_iter:
            if self._shutdown_requested:
                self._state_manager.save(self._state)
                return 130

            # Callback: iteration start
            if self._on_iteration_start:
                self._on_iteration_start(self._state.iteration, max_iter, phase)

            # Execute iteration
            result = self._run_iteration(phase, timeout)

            # Callback: iteration end
            if self._on_iteration_end:
                self._on_iteration_end(result)

            # Check signals
            if "LOOP_COMPLETE" in result.signals:
                self._state_manager.save(self._state)
                return 0

            if "PHASE_COMPLETE" in result.signals:
                if self._on_phase_complete:
                    self._on_phase_complete(phase)
                return 0  # Move to next phase

            # Update state
            self._state = LoopState(
                phase_index=self._state.phase_index,
                iteration=self._state.iteration + 1,
                consecutive_errors=(
                    0 if result.exit_code == 0 else self._state.consecutive_errors + 1
                ),
            )
            self._state_manager.save(self._state)

            # Check consecutive errors
            if self._state.consecutive_errors >= 3:
                return 4

            # Check runtime limit
            elapsed = time.time() - start_time
            if elapsed > self._config.max_runtime_minutes * 60:
                return 1

            # Delay before next iteration
            time.sleep(self._config.iteration_delay_seconds)

        return 1  # Max iterations reached

    def _run_iteration(self, phase: PhaseConfig, timeout: int) -> IterationResult:
        """Execute a single iteration and return result."""
        iter_start = time.time()
        output, exit_code = self._backend.execute(phase.prompt, timeout)
        duration = time.time() - iter_start

        signals = self._detect_signals(output)

        log_path = self._log_iteration(phase, output, exit_code, duration, signals)

        return IterationResult(
            output=output,
            exit_code=exit_code,
            duration=duration,
            signals=signals,
            log_path=log_path,
        )

    def _detect_signals(self, output: str) -> list[str]:
        """Scan output for completion signals."""
        signals: list[str] = []

        if self._config.completion_signal in output:
            signals.append("LOOP_COMPLETE")

        if self._config.phase_completion_signal in output:
            signals.append("PHASE_COMPLETE")

        return signals

    def _log_iteration(
        self,
        phase: PhaseConfig,
        output: str,
        exit_code: int,
        duration: float,
        signals: list[str],
    ) -> Path | None:
        """Write iteration log and return log file path."""
        if self._state is None:
            return None

        logs_dir = self._config.logs_dir
        logs_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now()
        filename = (
            f"{timestamp.strftime('%Y-%m-%d_%H-%M-%S')}_"
            f"{phase.id}_iter{self._state.iteration:03d}.log"
        )
        log_path = logs_dir / filename

        command = self._backend.build_command(phase.prompt)
        content = f"""================================================================================
RALPH LOOP - ITERATION LOG
================================================================================
Timestamp:   {timestamp.isoformat()}
Phase:       {phase.id}
Iteration:   {self._state.iteration}
Backend:     {self._backend.name}
Command:     {' '.join(command)}
================================================================================

[OUTPUT]
{output}

================================================================================
Exit Code:   {exit_code}
Duration:    {duration:.1f}s
Signals:     {', '.join(signals) if signals else 'None'}
================================================================================
"""

        log_path.write_text(content)
        return log_path

    def _setup_signal_handlers(self) -> None:
        """Setup graceful shutdown on SIGINT/SIGTERM."""

        def handler(signum: int, frame: object) -> None:
            self._shutdown_requested = True

        signal.signal(signal.SIGINT, handler)
        signal.signal(signal.SIGTERM, handler)
