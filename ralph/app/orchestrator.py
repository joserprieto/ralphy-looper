"""
Orchestrator — Core async loop logic for Ralph.

Non-blocking orchestration with health check watchdog and status callbacks.
Depends ONLY on ports, never on concrete implementations (ADR-001).
"""

from __future__ import annotations

import asyncio
import contextlib
import signal
import tempfile
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from ralph.app._mixin import _SIGNAL_LOOP, _SIGNAL_PHASE, _OrchestratorMixin
from ralph.ports.backend import BackendPort, OutputCallback
from ralph.ports.config import OrchestratorConfig, PhaseConfig
from ralph.ports.consensus import check_consensus, resolve_min_pass
from ralph.ports.errors import classify_exit_code
from ralph.ports.logging import IterationLogPort
from ralph.ports.state import LoopState, StatePort
from ralph.ports.status import HealthStatus, LoopPhaseState, LoopStatus
from ralph.ports.verification import VerificationResult

if TYPE_CHECKING:
    from ralph.ports.verification import VerificationPort


class Orchestrator(_OrchestratorMixin):
    """
    Core Ralph Loop orchestrator.

    Executes phases sequentially with async backend execution,
    concurrent health monitoring, and status callbacks.
    """

    def __init__(
        self,
        config: OrchestratorConfig,
        backend: BackendPort,
        state_manager: StatePort,
        *,
        on_status_change: Callable[[LoopStatus], None] | None = None,
        on_output: OutputCallback | None = None,
        log_port: IterationLogPort | None = None,
        verifiers: list[VerificationPort] | None = None,
        skip_verification: bool = False,
    ) -> None:
        self._config = config
        self._backend = backend
        self._state_manager = state_manager
        self._on_status_change = on_status_change
        self._on_output = on_output
        self._log_port = log_port
        self._verifiers: list[VerificationPort] = verifiers or []
        self._skip_verification = skip_verification

        self._state: LoopState | None = None
        self._last_heartbeat: float = 0.0
        self._shutdown_requested = False
        self._feedback_prompt: Path | None = None
        self._verification_retries: dict[int, int] = {}

    async def run(self) -> int:
        """
        Execute the orchestration loop asynchronously.

        Returns:
            Exit code:
                0 - Success (completion signal)
                1 - Max iterations/runtime reached
                4 - Too many consecutive errors
                5 - Health check abort
                6 - Verification failed (retries exhausted or abort)
                130 - User interrupt (SIGINT/SIGTERM/SIGHUP)
        """
        self._setup_signal_handlers()
        self._state = await asyncio.to_thread(self._state_manager.load)

        # Validate phase index
        if self._state.phase_index >= len(self._config.phases):
            self._state = LoopState(phase_index=0, iteration=1)
            await asyncio.to_thread(self._state_manager.save, self._state)

        loop_task: asyncio.Task[int] = asyncio.create_task(self._run_loop())
        health_task: asyncio.Task[int | None] = asyncio.create_task(self._health_check(loop_task))

        try:
            done, pending = await asyncio.wait(
                {loop_task, health_task},
                return_when=asyncio.FIRST_COMPLETED,
            )

            # Cancel pending tasks
            for task in pending:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task

            # Determine result
            if loop_task.done() and not loop_task.cancelled():
                return loop_task.result()

            if health_task.done() and not health_task.cancelled():
                health_result = health_task.result()
                if health_result is not None:
                    return health_result

            return 1  # Fallback

        except asyncio.CancelledError:
            return 130
        finally:
            self._cleanup_signal_handlers()

    async def _run_loop(self) -> int:
        """Run the main orchestration loop across all phases."""
        start_time = time.time()

        while self._state is not None and self._state.phase_index < len(self._config.phases):
            if self._shutdown_requested:
                await asyncio.to_thread(self._state_manager.save, self._state)
                return 130

            result = await self._run_phase(self._state.phase_index, start_time)
            if result != 0:
                return result

            # Move to next phase
            self._state = LoopState(
                phase_index=self._state.phase_index + 1,
                iteration=1,
            )
            await asyncio.to_thread(self._state_manager.save, self._state)

        self._notify(LoopStatus(state=LoopPhaseState.COMPLETED, health=HealthStatus.HEALTHY))
        return 0  # All phases complete

    async def _run_phase(self, phase_index: int, start_time: float) -> int:
        """Run a single phase. Returns exit code or 0 to continue."""
        phase = self._config.phases[phase_index]
        max_iter = phase.max_iterations or self._config.max_iterations
        timeout = self._config.backend_timeout_seconds

        while self._state is not None and self._state.iteration <= max_iter:
            if self._shutdown_requested:
                await asyncio.to_thread(self._state_manager.save, self._state)
                return 130

            # Notify: executing
            elapsed = time.time() - start_time
            self._notify(
                LoopStatus(
                    phase=phase.id,
                    iteration=self._state.iteration,
                    state=LoopPhaseState.EXECUTING,
                    health=HealthStatus.HEALTHY,
                    elapsed_seconds=elapsed,
                    consecutive_errors=self._state.consecutive_errors,
                )
            )

            # Execute iteration — use feedback prompt if available
            iter_start = time.time()
            self._last_heartbeat = iter_start

            prompt_to_use = self._feedback_prompt or phase.prompt
            output, exit_code = await self._backend.execute(
                prompt_to_use,
                timeout,
                on_output=self._on_output,
            )

            self._last_heartbeat = time.time()
            duration = self._last_heartbeat - iter_start

            signals = self._detect_signals(output)
            await asyncio.to_thread(
                self._log_iteration, phase, output, exit_code, duration, signals
            )

            # Check signals — both pass through verification gate
            if _SIGNAL_LOOP in signals or _SIGNAL_PHASE in signals:
                verification_passed = await self._verify_phase_if_enabled(
                    phase, phase_index, output
                )
                if verification_passed:
                    self._cleanup_feedback_prompt()
                    self._notify(
                        LoopStatus(
                            phase=phase.id,
                            iteration=self._state.iteration,
                            state=LoopPhaseState.COMPLETED,
                            health=HealthStatus.HEALTHY,
                        )
                    )
                    if _SIGNAL_LOOP in signals:
                        await asyncio.to_thread(self._state_manager.save, self._state)
                    return 0
                else:
                    # Verification failed — handle retry or abort
                    abort_code = self._handle_verification_failure(phase_index)
                    if abort_code is not None:
                        self._cleanup_feedback_prompt()
                        return abort_code
                    # Retry: increment iteration and continue loop
                    self._state = LoopState(
                        phase_index=self._state.phase_index,
                        iteration=self._state.iteration + 1,
                    )
                    await asyncio.to_thread(self._state_manager.save, self._state)
                    continue

            # No signal detected — normal iteration progression
            # Update state
            self._state = LoopState(
                phase_index=self._state.phase_index,
                iteration=self._state.iteration + 1,
                consecutive_errors=(0 if exit_code == 0 else self._state.consecutive_errors + 1),
            )
            await asyncio.to_thread(self._state_manager.save, self._state)

            # Check consecutive errors
            if self._state.consecutive_errors >= self._config.max_consecutive_errors:
                error_kind = classify_exit_code(exit_code)
                self._notify(
                    LoopStatus(
                        phase=phase.id,
                        state=LoopPhaseState.ERROR,
                        health=HealthStatus.UNHEALTHY,
                        consecutive_errors=self._state.consecutive_errors,
                        error_kind=error_kind.value if error_kind else None,
                    )
                )
                return 4

            # Check runtime limit
            elapsed = time.time() - start_time
            if elapsed > self._config.max_runtime_minutes * 60:
                return 1

            # Delay before next iteration: backoff on error, fixed delay on success
            if self._state.consecutive_errors > 0:
                backoff = min(
                    self._config.retry_base_delay_seconds
                    * (2 ** (self._state.consecutive_errors - 1)),
                    self._config.retry_max_delay_seconds,
                )
                await asyncio.sleep(backoff)
            elif self._config.iteration_delay_seconds > 0:
                await asyncio.sleep(self._config.iteration_delay_seconds)

        return 1  # Max iterations reached

    # --- Verification gate methods ---

    async def _verify_phase_if_enabled(
        self,
        phase: PhaseConfig,
        phase_index: int,
        output: str,
    ) -> bool:
        """
        Run verification if enabled. Returns True if verification passes or is skipped.
        """
        if self._skip_verification or not self._verifiers:
            return True

        # Resolve per-phase verify override
        phase_verify = phase.verify
        if phase_verify is False:
            return True
        if phase_verify is None and not self._config.verify_phases:
            return True

        # Notify: verifying
        self._notify(
            LoopStatus(
                phase=phase.id,
                iteration=self._state.iteration if self._state else 0,
                state=LoopPhaseState.VERIFYING,
                health=HealthStatus.HEALTHY,
            )
        )

        # Resolve which verifiers to use
        active_verifiers = self._resolve_verifiers(phase)
        if not active_verifiers:
            return True

        # Run verifiers concurrently
        tasks = [v.verify(phase, output) for v in active_verifiers]
        raw_results = await asyncio.gather(*tasks, return_exceptions=True)

        # Convert exceptions to failed results
        results: list[VerificationResult] = []
        for i, raw in enumerate(raw_results):
            if isinstance(raw, BaseException):
                results.append(
                    VerificationResult(
                        passed=False,
                        reason=f"Verifier raised exception: {raw}",
                        verifier_name=active_verifiers[i].name,
                    )
                )
            else:
                results.append(raw)

        # Resolve consensus
        consensus = phase.verification_consensus or self._config.verification_consensus
        min_pass_val = resolve_min_pass(
            consensus=consensus,
            min_pass=phase.min_pass,
            num_backends=len(active_verifiers),
        )
        passed = check_consensus(results, min_pass_val)

        if not passed:
            self._build_feedback_prompt(phase, results)

        return passed

    def _resolve_verifiers(self, phase: PhaseConfig) -> list[VerificationPort]:
        """Resolve which verifiers to use for a phase."""
        if phase.verification_backends:
            names = set(phase.verification_backends)
            return [v for v in self._verifiers if v.name in names]
        return list(self._verifiers)

    def _handle_verification_failure(self, phase_index: int) -> int | None:
        """Handle verification failure. Returns exit code or None to retry."""
        if self._config.on_verification_failure == "abort":
            return 6

        retries = self._verification_retries.get(phase_index, 0)
        if retries >= self._config.max_verification_retries:
            return 6

        self._verification_retries[phase_index] = retries + 1
        return None

    def _build_feedback_prompt(
        self,
        phase: PhaseConfig,
        results: list[VerificationResult],
    ) -> None:
        """Build a feedback prompt from failed verification results."""
        # Clean up previous feedback prompt
        self._cleanup_feedback_prompt()

        # Read original prompt
        try:
            original = phase.prompt.read_text()
        except OSError:
            original = f"Phase: {phase.id}"

        # Collect feedback from failed verifiers only
        feedback_lines: list[str] = []
        for r in results:
            if not r.passed:
                feedback_lines.append(f"### Verifier: {r.verifier_name}")
                feedback_lines.append(f"**Reason:** {r.reason}")
                if r.details:
                    feedback_lines.append("**Details:**")
                    for d in r.details:
                        feedback_lines.append(f"- {d}")
                feedback_lines.append("")

        feedback_section = "\n".join(feedback_lines)
        content = f"""{original}

---

## VERIFICATION FEEDBACK

The previous attempt did not pass verification. Please address the following issues:

{feedback_section}
"""
        # Write to temp file
        fd, path = tempfile.mkstemp(suffix=".md", prefix="ralph-feedback-")
        import os

        os.close(fd)
        feedback_path = Path(path)
        feedback_path.write_text(content)
        self._feedback_prompt = feedback_path

    def _cleanup_feedback_prompt(self) -> None:
        """Remove temp feedback prompt file if it exists."""
        if self._feedback_prompt is not None:
            self._feedback_prompt.unlink(missing_ok=True)
            self._feedback_prompt = None

    async def _health_check(self, loop_task: asyncio.Task[int]) -> int | None:
        """Monitor heartbeat and detect hangs."""
        health_interval = self._config.health_check_interval_seconds
        timeout_threshold = (
            self._config.backend_timeout_seconds * self._config.health_timeout_multiplier
        )

        while not loop_task.done():
            await asyncio.sleep(health_interval)

            if loop_task.done():
                break

            if self._last_heartbeat > 0:
                since_heartbeat = time.time() - self._last_heartbeat
                if since_heartbeat > timeout_threshold:
                    self._notify(
                        LoopStatus(
                            state=LoopPhaseState.ERROR,
                            health=HealthStatus.UNHEALTHY,
                            output_preview="Health check: heartbeat timeout",
                        )
                    )

                    return 5  # Health abort

        return None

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

        command = self._backend.build_command(phase.prompt)

        # Delegate to log port if available
        if self._log_port is not None:
            return self._log_port.log_iteration(
                phase=phase,
                iteration=self._state.iteration,
                backend_name=self._backend.name,
                command=command,
                output=output,
                exit_code=exit_code,
                duration=duration,
                signals=signals,
            )

        # Inline fallback (for backward compat when no log_port injected)
        logs_dir = self._config.logs_dir
        logs_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now(tz=UTC)
        filename = (
            f"{timestamp.strftime('%Y-%m-%d_%H-%M-%S')}_"
            f"{phase.id}_iter{self._state.iteration:03d}.log"
        )
        log_path = logs_dir / filename

        content = self._format_log_content(
            header="RALPH LOOP - ITERATION LOG",
            timestamp_iso=timestamp.isoformat(),
            phase_id=phase.id,
            iteration=self._state.iteration,
            backend_name=self._backend.name,
            command_str=" ".join(command),
            output=output,
            exit_code=exit_code,
            duration=duration,
            signals=signals,
        )

        try:
            log_path.write_text(content)
        except OSError as e:
            import sys

            print(f"[Ralph] Warning: Failed to write log: {e}", file=sys.stderr)
            return None

        self._rotate_logs(logs_dir)
        return log_path

    def _setup_signal_handlers(self) -> None:
        """Setup graceful shutdown on SIGINT/SIGTERM/SIGHUP using asyncio handlers."""
        try:
            loop = asyncio.get_running_loop()
            for sig in (signal.SIGINT, signal.SIGTERM):
                loop.add_signal_handler(sig, self._request_shutdown)
            # SIGHUP not available on Windows
            if hasattr(signal, "SIGHUP"):
                loop.add_signal_handler(signal.SIGHUP, self._request_shutdown)
        except (NotImplementedError, RuntimeError):
            # Fallback for environments where loop signal handlers aren't supported
            pass

    def _cleanup_signal_handlers(self) -> None:
        """Remove signal handlers installed by _setup_signal_handlers."""
        try:
            loop = asyncio.get_running_loop()
            for sig in (signal.SIGINT, signal.SIGTERM):
                loop.remove_signal_handler(sig)
            if hasattr(signal, "SIGHUP"):
                loop.remove_signal_handler(signal.SIGHUP)
        except (NotImplementedError, RuntimeError):
            pass

    def _request_shutdown(self) -> None:
        """Mark shutdown as requested — checked in the run loop."""
        self._shutdown_requested = True

    def _rotate_logs(self, logs_dir: Path) -> None:
        """Delete oldest log files if count exceeds max_log_files."""
        max_files = self._config.max_log_files
        if max_files <= 0:
            return

        log_files = sorted(logs_dir.glob("*.log"), key=lambda p: p.stat().st_mtime)
        while len(log_files) > max_files:
            oldest = log_files.pop(0)
            oldest.unlink(missing_ok=True)

    def _notify(self, status: LoopStatus) -> None:
        """Invoke status change callback if set."""
        if self._on_status_change:
            self._on_status_change(status)
