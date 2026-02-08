"""
Unit tests for the orchestrator.

Tests the core loop logic using test mothers.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.app.orchestrator import Orchestrator
from ralph.ports.config import OrchestratorConfig, PhaseConfig
from tests.mothers.backend_mother import BackendMother
from tests.mothers.config_mother import ConfigMother
from tests.mothers.state_mother import StateMother


class TestOrchestrator:
    """Tests for Orchestrator."""

    @pytest.fixture
    def prompt_file(self, tmp_path: Path) -> Path:
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test Prompt")
        return prompt

    @pytest.fixture
    def basic_config(self, tmp_path: Path, prompt_file: Path) -> OrchestratorConfig:
        """Create a basic test configuration using ConfigMother."""
        return ConfigMother.config(
            phases=(ConfigMother.phase(id="phase-1", prompt=prompt_file, max_iterations=5),),
            backend_name="mock",
            max_iterations=10,
            iteration_delay_seconds=0,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )

    def test_detects_phase_complete(self, basic_config: OrchestratorConfig, tmp_path: Path) -> None:
        """Orchestrator detects PHASE_COMPLETE signal."""
        backend = BackendMother.fake_with_responses(
            [
                ("Working...", 0),
                ("Done!\nPHASE_COMPLETE: phase-1", 0),
            ]
        )
        state_mgr = StateMother.fake_manager()

        orchestrator = Orchestrator(
            config=basic_config,
            backend=backend,
            state_manager=state_mgr,
        )

        exit_code = orchestrator.run()

        assert exit_code == 0
        assert backend.call_count == 2

    def test_detects_loop_complete(self, basic_config: OrchestratorConfig, tmp_path: Path) -> None:
        """Orchestrator detects LOOP_COMPLETE signal."""
        backend = BackendMother.fake_with_responses(
            [
                ("Final result\nLOOP_COMPLETE", 0),
            ]
        )
        state_mgr = StateMother.fake_manager()

        orchestrator = Orchestrator(
            config=basic_config,
            backend=backend,
            state_manager=state_mgr,
        )

        exit_code = orchestrator.run()

        assert exit_code == 0
        assert backend.call_count == 1

    def test_max_iterations_reached(
        self, basic_config: OrchestratorConfig, tmp_path: Path, prompt_file: Path
    ) -> None:
        """Orchestrator stops at max iterations."""
        backend = BackendMother.fake(output="Still working...")
        state_mgr = StateMother.fake_manager()

        config = ConfigMother.config(
            phases=(ConfigMother.phase(id="phase-1", prompt=prompt_file, max_iterations=3),),
            backend_name="mock",
            iteration_delay_seconds=0,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )

        orchestrator = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )

        exit_code = orchestrator.run()

        assert exit_code == 1
        assert backend.call_count == 3

    def test_consecutive_errors_abort(
        self, basic_config: OrchestratorConfig, tmp_path: Path
    ) -> None:
        """Orchestrator aborts after 3 consecutive errors."""
        backend = BackendMother.fake_failing()
        state_mgr = StateMother.fake_manager()

        orchestrator = Orchestrator(
            config=basic_config,
            backend=backend,
            state_manager=state_mgr,
        )

        exit_code = orchestrator.run()

        assert exit_code == 4
        assert backend.call_count == 3

    def test_state_persisted_between_iterations(
        self, basic_config: OrchestratorConfig, tmp_path: Path
    ) -> None:
        """State is saved after each iteration."""
        backend = BackendMother.fake_with_responses(
            [
                ("Working...", 0),
                ("PHASE_COMPLETE", 0),
            ]
        )
        state_mgr = StateMother.fake_manager()

        orchestrator = Orchestrator(
            config=basic_config,
            backend=backend,
            state_manager=state_mgr,
        )

        orchestrator.run()

        assert state_mgr.save_count > 0
        assert state_mgr.current_state.phase_index == 1  # Moved to next phase

    def test_dry_run_validates(self, basic_config: OrchestratorConfig, tmp_path: Path) -> None:
        """Dry run validates configuration."""
        backend = BackendMother.fake()
        state_mgr = StateMother.fake_manager()

        orchestrator = Orchestrator(
            config=basic_config,
            backend=backend,
            state_manager=state_mgr,
        )

        errors = orchestrator.run_dry()

        assert len(errors) == 0

    def test_dry_run_detects_missing_prompt(self, tmp_path: Path) -> None:
        """Dry run detects missing prompt files."""
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=tmp_path / "nonexistent.md"),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        backend = BackendMother.fake()
        state_mgr = StateMother.fake_manager()

        orchestrator = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )

        errors = orchestrator.run_dry()

        assert len(errors) == 1
        assert "not found" in errors[0]

    def test_callbacks_invoked(self, basic_config: OrchestratorConfig, tmp_path: Path) -> None:
        """Callbacks are invoked at correct times."""
        backend = BackendMother.fake_with_responses([("PHASE_COMPLETE", 0)])
        state_mgr = StateMother.fake_manager()

        iteration_starts: list[int] = []
        iteration_ends: list[int] = []
        phase_completes: list[str] = []

        def on_start(iteration: int, max_iter: int, phase: PhaseConfig) -> None:
            iteration_starts.append(iteration)

        def on_end(result: object) -> None:
            iteration_ends.append(1)

        def on_phase(phase: PhaseConfig) -> None:
            phase_completes.append(phase.id)

        orchestrator = Orchestrator(
            config=basic_config,
            backend=backend,
            state_manager=state_mgr,
            on_iteration_start=on_start,
            on_iteration_end=on_end,
            on_phase_complete=on_phase,
        )

        orchestrator.run()

        assert iteration_starts == [1]
        assert len(iteration_ends) == 1
        assert phase_completes == ["phase-1"]

    def test_custom_max_consecutive_errors(
        self, basic_config: OrchestratorConfig, tmp_path: Path, prompt_file: Path
    ) -> None:
        """Custom max_consecutive_errors threshold is respected."""
        backend = BackendMother.fake_failing()
        state_mgr = StateMother.fake_manager()

        config = ConfigMother.config(
            phases=basic_config.phases,
            backend_name="mock",
            iteration_delay_seconds=0,
            max_consecutive_errors=5,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )

        orchestrator = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )

        exit_code = orchestrator.run()

        assert exit_code == 4
        assert backend.call_count == 5

    def test_log_contains_utc_timestamp(
        self, basic_config: OrchestratorConfig, tmp_path: Path
    ) -> None:
        """Log files contain UTC timestamps."""
        backend = BackendMother.fake_with_responses([("PHASE_COMPLETE", 0)])
        state_mgr = StateMother.fake_manager()

        orchestrator = Orchestrator(
            config=basic_config,
            backend=backend,
            state_manager=state_mgr,
        )

        orchestrator.run()

        log_files = list(basic_config.logs_dir.glob("*.log"))
        assert len(log_files) >= 1
        content = log_files[0].read_text()
        assert "+00:00" in content

    def test_log_write_error_does_not_crash(
        self, basic_config: OrchestratorConfig, tmp_path: Path, monkeypatch: object
    ) -> None:
        """Log write failures should not crash the orchestrator."""
        import builtins

        backend = BackendMother.fake_with_responses([("PHASE_COMPLETE", 0)])
        state_mgr = StateMother.fake_manager()

        orchestrator = Orchestrator(
            config=basic_config,
            backend=backend,
            state_manager=state_mgr,
        )

        basic_config.logs_dir.mkdir(parents=True, exist_ok=True)
        original_open = builtins.open

        def failing_open(*args: object, **kwargs: object) -> object:
            path_str = str(args[0]) if args else ""
            if ".log" in path_str:
                raise OSError("Disk full")
            return original_open(*args, **kwargs)  # type: ignore[arg-type]

        monkeypatch.setattr(builtins, "open", failing_open)  # type: ignore[attr-defined]

        exit_code = orchestrator.run()
        assert exit_code == 0

    def test_multi_phase_execution(self, tmp_path: Path) -> None:
        """Orchestrator executes multiple phases sequentially."""
        prompt1 = tmp_path / "phase1.md"
        prompt2 = tmp_path / "phase2.md"
        prompt1.write_text("# Phase 1")
        prompt2.write_text("# Phase 2")

        config = ConfigMother.config(
            phases=(
                ConfigMother.phase(id="phase-1", prompt=prompt1, max_iterations=5),
                ConfigMother.phase(id="phase-2", prompt=prompt2, max_iterations=5),
            ),
            backend_name="mock",
            iteration_delay_seconds=0,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )

        backend = BackendMother.fake_with_responses(
            [
                ("Phase 1 working...", 0),
                ("PHASE_COMPLETE", 0),
                ("Phase 2 working...", 0),
                ("LOOP_COMPLETE", 0),
            ]
        )
        state_mgr = StateMother.fake_manager()

        orchestrator = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
        )

        exit_code = orchestrator.run()

        assert exit_code == 0
        assert backend.call_count == 4
