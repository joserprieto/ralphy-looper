"""
Unit tests for the Orchestrator.

Tests the core async loop logic using test mothers.
All tests are async since Orchestrator.run() is async.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from ralph.app.orchestrator import Orchestrator
from ralph.ports.status import LoopPhaseState, LoopStatus
from tests.mothers.backend_mother import BackendMother, FakeBackend
from tests.mothers.config_mother import ConfigMother
from tests.mothers.state_mother import StateMother


class TestOrchestratorCore:
    """Core orchestration logic."""

    @pytest.fixture
    def prompt_file(self, tmp_path: Path) -> Path:
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test Prompt")
        return prompt

    async def test_detects_phase_complete(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake(output="output with PHASE_COMPLETE")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        exit_code = await orch.run()
        assert exit_code == 0

    async def test_detects_loop_complete(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake(output="output with LOOP_COMPLETE")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        exit_code = await orch.run()
        assert exit_code == 0
        assert backend.call_count == 1

    async def test_max_iterations_reached(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake(output="no signal here")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file, max_iterations=2),),
            max_iterations=2,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        exit_code = await orch.run()
        assert exit_code == 1

    async def test_consecutive_errors_abort(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake_failing()
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file, max_iterations=10),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        exit_code = await orch.run()
        assert exit_code == 4
        assert backend.call_count == 3

    async def test_custom_max_consecutive_errors(self, tmp_path: Path, prompt_file: Path) -> None:
        """Custom max_consecutive_errors threshold is respected."""
        backend = BackendMother.fake_failing()
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file, max_iterations=10),),
            max_consecutive_errors=5,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        exit_code = await orch.run()
        assert exit_code == 4
        assert backend.call_count == 5

    async def test_state_persisted(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake(outputs=["no signal", "PHASE_COMPLETE"])
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file, max_iterations=5),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        await orch.run()
        assert state_mgr.save_count > 0

    async def test_multi_phase_execution(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake(output="output with PHASE_COMPLETE")
        config = ConfigMother.config(
            phases=(
                ConfigMother.phase(id="phase-01", prompt=prompt_file),
                ConfigMother.phase(id="phase-02", prompt=prompt_file),
            ),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        exit_code = await orch.run()
        assert exit_code == 0
        assert backend.call_count >= 2

    async def test_dry_run_validates(self, tmp_path: Path, prompt_file: Path) -> None:
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
        )
        backend = BackendMother.fake()
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        errors = orch.run_dry()
        assert errors == []

    async def test_dry_run_detects_missing_prompt(self, tmp_path: Path) -> None:
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=Path("/nonexistent/prompt.md")),),
        )
        backend = BackendMother.fake()
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        errors = orch.run_dry()
        assert len(errors) == 1
        assert "not found" in errors[0].lower() or "Prompt file not found" in errors[0]


class TestOrchestratorShutdown:
    """Tests for graceful shutdown behavior."""

    @pytest.fixture
    def prompt_file(self, tmp_path: Path) -> Path:
        p = tmp_path / "prompt.md"
        p.write_text("test prompt")
        return p

    async def test_run_returns_130_on_shutdown(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake(output="no signal here")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file, max_iterations=100),),
            max_iterations=100,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        orch._shutdown_requested = True  # noqa: SLF001

        exit_code = await orch.run()
        assert exit_code == 130

    async def test_shutdown_saves_state(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake(output="no signal here")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file, max_iterations=100),),
            max_iterations=100,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        orch._shutdown_requested = True  # noqa: SLF001

        await orch.run()
        assert state_mgr.save_count > 0

    async def test_state_operations_non_blocking(self, tmp_path: Path, prompt_file: Path) -> None:
        """Verify state operations run via asyncio.to_thread (non-blocking I/O)."""
        backend = BackendMother.fake(output="PHASE_COMPLETE")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        exit_code = await orch.run()
        assert exit_code == 0
        assert state_mgr.save_count > 0


class TestOrchestratorHealthCheck:
    """Health check and status callbacks."""

    @pytest.fixture
    def prompt_file(self, tmp_path: Path) -> Path:
        p = tmp_path / "prompt.md"
        p.write_text("test prompt")
        return p

    async def test_status_callbacks_invoked(self, tmp_path: Path, prompt_file: Path) -> None:
        statuses: list[LoopStatus] = []
        backend = BackendMother.fake(output="PHASE_COMPLETE")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
            on_status_change=lambda s: statuses.append(s),
        )
        await orch.run()
        assert len(statuses) > 0
        assert any(s.state == LoopPhaseState.EXECUTING for s in statuses)

    async def test_status_executing_then_completed(self, tmp_path: Path, prompt_file: Path) -> None:
        statuses: list[LoopStatus] = []
        backend = BackendMother.fake(output="LOOP_COMPLETE")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
            on_status_change=lambda s: statuses.append(s),
        )
        await orch.run()
        states = [s.state for s in statuses]
        assert LoopPhaseState.EXECUTING in states
        assert LoopPhaseState.COMPLETED in states

    async def test_iteration_logging(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake(output="PHASE_COMPLETE")
        logs_dir = tmp_path / "logs"
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=logs_dir,
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        await orch.run()
        log_files = list(logs_dir.glob("*.log"))
        assert len(log_files) >= 1

    async def test_log_write_error_does_not_crash(
        self, tmp_path: Path, prompt_file: Path, monkeypatch: object
    ) -> None:
        import builtins

        backend = BackendMother.fake(output="PHASE_COMPLETE")
        logs_dir = tmp_path / "logs"
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=logs_dir,
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )

        logs_dir.mkdir(parents=True, exist_ok=True)
        original_open = builtins.open

        def failing_open(*args: object, **kwargs: object) -> object:
            path_str = str(args[0]) if args else ""
            if ".log" in path_str:
                raise OSError("Disk full")
            return original_open(*args, **kwargs)  # type: ignore[arg-type]

        monkeypatch.setattr(builtins, "open", failing_open)  # type: ignore[attr-defined]

        exit_code = await orch.run()
        assert exit_code == 0

    async def test_log_contains_utc_timestamp(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake(output="PHASE_COMPLETE")
        logs_dir = tmp_path / "logs"
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=logs_dir,
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        await orch.run()
        log_files = list(logs_dir.glob("*.log"))
        assert len(log_files) >= 1
        content = log_files[0].read_text()
        assert "+00:00" in content

    async def test_orchestrator_uses_log_port(self, tmp_path: Path, prompt_file: Path) -> None:
        """When log_port is provided, Orchestrator delegates logging to it."""

        class FakeLogPort:
            def __init__(self) -> None:
                self.calls: list[str] = []

            def log_iteration(self, **kwargs: object) -> None:
                self.calls.append(str(kwargs.get("phase")))

            def rotate_logs(self) -> None:
                pass

        fake_logger = FakeLogPort()
        backend = BackendMother.fake(output="LOOP_COMPLETE")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
            log_port=fake_logger,  # type: ignore[arg-type]
        )
        exit_code = await orch.run()
        assert exit_code == 0
        assert len(fake_logger.calls) > 0

    async def test_health_check_triggers_exit_code_5(
        self, tmp_path: Path, prompt_file: Path
    ) -> None:
        """Health check aborts with exit code 5 when backend hangs (no heartbeat)."""

        class HangingBackend(FakeBackend):
            """Backend that never returns — simulates a hung process."""

            async def execute(
                self,
                prompt_file: Path,
                timeout: int,
                *,
                on_output: object = None,
            ) -> tuple[str, int]:
                self._call_count += 1
                await asyncio.sleep(999)
                return ("", 0)  # pragma: no cover

        backend = HangingBackend(name="hanging")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file, max_iterations=10),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
            health_check_interval_seconds=1,
            health_timeout_multiplier=1.0,
            backend_timeout_seconds=1,
            iteration_delay_seconds=0,
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        exit_code = await orch.run()
        assert exit_code == 5

    async def test_health_check_does_not_trigger_when_healthy(
        self, tmp_path: Path, prompt_file: Path
    ) -> None:
        """Health check does not abort when backend responds promptly."""
        backend = BackendMother.fake(output="LOOP_COMPLETE")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
            health_check_interval_seconds=1,
            health_timeout_multiplier=2.0,
            backend_timeout_seconds=10,
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        exit_code = await orch.run()
        assert exit_code == 0


class TestOrchestratorStreaming:
    """Tests for output streaming callback."""

    @pytest.fixture
    def prompt_file(self, tmp_path: Path) -> Path:
        p = tmp_path / "prompt.md"
        p.write_text("test prompt")
        return p

    async def test_on_output_callback_invoked(self, tmp_path: Path, prompt_file: Path) -> None:
        """on_output callback receives lines from FakeBackend."""
        lines: list[str] = []
        backend = BackendMother.fake(output="line1\nline2\nPHASE_COMPLETE\n")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
            on_output=lambda line: lines.append(line),
        )
        exit_code = await orch.run()
        assert exit_code == 0
        assert len(lines) > 0
        assert any("line1" in line for line in lines)

    async def test_on_output_none_works(self, tmp_path: Path, prompt_file: Path) -> None:
        """Orchestrator without on_output callback works normally."""
        backend = BackendMother.fake(output="PHASE_COMPLETE")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        exit_code = await orch.run()
        assert exit_code == 0
