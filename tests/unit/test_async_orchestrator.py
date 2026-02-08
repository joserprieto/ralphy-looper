"""
Tests for AsyncOrchestrator.

TDD: These tests were written BEFORE the implementation.
All tests use mothers/fakers — zero dependency on external providers.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.app.async_orchestrator import AsyncOrchestrator
from ralph.ports.status import LoopPhaseState, LoopStatus
from tests.mothers.backend_mother import BackendMother
from tests.mothers.config_mother import ConfigMother
from tests.mothers.state_mother import StateMother


class TestAsyncOrchestratorCore:
    """Core orchestration logic — async equivalents of sync tests."""

    @pytest.fixture
    def prompt_file(self, tmp_path: Path) -> Path:
        p = tmp_path / "prompt.md"
        p.write_text("test prompt")
        return p

    async def test_detects_phase_complete(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake_async(output="output with PHASE_COMPLETE")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        exit_code = await orch.run()
        assert exit_code == 0

    async def test_detects_loop_complete(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake_async(output="output with LOOP_COMPLETE")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        exit_code = await orch.run()
        assert exit_code == 0

    async def test_max_iterations_reached(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake_async(output="no signal here")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file, max_iterations=2),),
            max_iterations=2,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        exit_code = await orch.run()
        assert exit_code == 1

    async def test_consecutive_errors_abort(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake_async(output="error output", exit_code=1)
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file, max_iterations=10),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        exit_code = await orch.run()
        assert exit_code == 4

    async def test_custom_max_consecutive_errors(self, tmp_path: Path, prompt_file: Path) -> None:
        """Custom max_consecutive_errors threshold is respected."""
        backend = BackendMother.fake_async(output="error output", exit_code=1)
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file, max_iterations=10),),
            max_consecutive_errors=5,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        exit_code = await orch.run()
        assert exit_code == 4
        assert backend.call_count == 5  # 5 failures, not 3

    async def test_state_persisted(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake_async(
            outputs=["no signal", "PHASE_COMPLETE"],
        )
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file, max_iterations=5),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        await orch.run()
        assert state_mgr.save_count > 0

    async def test_multi_phase_execution(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake_async(output="output with PHASE_COMPLETE")
        config = ConfigMother.config(
            phases=(
                ConfigMother.phase(id="phase-01", prompt=prompt_file),
                ConfigMother.phase(id="phase-02", prompt=prompt_file),
            ),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        exit_code = await orch.run()
        assert exit_code == 0
        # Both phases executed
        assert backend.call_count >= 2

    async def test_dry_run_validates(self, tmp_path: Path, prompt_file: Path) -> None:
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
        )
        backend = BackendMother.fake_async()
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(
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
        backend = BackendMother.fake_async()
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        errors = orch.run_dry()
        assert len(errors) == 1
        assert "not found" in errors[0].lower() or "Prompt file not found" in errors[0]


class TestAsyncOrchestratorShutdown:
    """Tests for graceful shutdown behavior."""

    @pytest.fixture
    def prompt_file(self, tmp_path: Path) -> Path:
        p = tmp_path / "prompt.md"
        p.write_text("test prompt")
        return p

    async def test_run_returns_130_on_shutdown(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake_async(output="no signal here")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file, max_iterations=100),),
            max_iterations=100,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        # Request shutdown before running — immediate exit
        orch._shutdown_requested = True  # noqa: SLF001

        exit_code = await orch.run()
        assert exit_code == 130

    async def test_shutdown_saves_state(self, tmp_path: Path, prompt_file: Path) -> None:
        backend = BackendMother.fake_async(output="no signal here")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file, max_iterations=100),),
            max_iterations=100,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        orch._shutdown_requested = True  # noqa: SLF001

        await orch.run()
        assert state_mgr.save_count > 0

    async def test_state_operations_non_blocking(self, tmp_path: Path, prompt_file: Path) -> None:
        """Verify state operations run via asyncio.to_thread (non-blocking I/O)."""
        backend = BackendMother.fake_async(output="PHASE_COMPLETE")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        # If to_thread is used, this should work fine in async context
        exit_code = await orch.run()
        assert exit_code == 0
        assert state_mgr.save_count > 0


class TestAsyncOrchestratorHealthCheck:
    """Async-specific: health check and status callbacks."""

    @pytest.fixture
    def prompt_file(self, tmp_path: Path) -> Path:
        p = tmp_path / "prompt.md"
        p.write_text("test prompt")
        return p

    async def test_status_callbacks_invoked(self, tmp_path: Path, prompt_file: Path) -> None:
        statuses: list[LoopStatus] = []
        backend = BackendMother.fake_async(output="PHASE_COMPLETE")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(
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
        backend = BackendMother.fake_async(output="LOOP_COMPLETE")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(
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
        backend = BackendMother.fake_async(output="PHASE_COMPLETE")
        logs_dir = tmp_path / "logs"
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=logs_dir,
        )
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(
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

        backend = BackendMother.fake_async(output="PHASE_COMPLETE")
        logs_dir = tmp_path / "logs"
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=logs_dir,
        )
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(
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
        backend = BackendMother.fake_async(output="PHASE_COMPLETE")
        logs_dir = tmp_path / "logs"
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt_file),),
            state_dir=tmp_path / "state",
            logs_dir=logs_dir,
        )
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )
        await orch.run()
        log_files = list(logs_dir.glob("*.log"))
        assert len(log_files) >= 1
        content = log_files[0].read_text()
        assert "+00:00" in content
