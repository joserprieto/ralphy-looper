"""
Unit tests for the orchestrator.

Tests the core loop logic with mock backends.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

import pytest

from ralph.app.orchestrator import Orchestrator
from ralph.app.state import FileStateManager
from ralph.ports.config import OrchestratorConfig, PhaseConfig
from ralph.ports.state import LoopState


class MockBackend:
    """
    Mock backend for testing.

    Allows configuring output and exit codes for each iteration.
    """

    def __init__(self, outputs: list[tuple[str, int]] | None = None) -> None:
        """
        Initialize mock backend.

        Args:
            outputs: List of (output_string, exit_code) tuples.
                     If None, uses default success response.
        """
        self._outputs = outputs or [("Mock output", 0)]
        self._call_count = 0
        self._name = "mock"

    @property
    def name(self) -> str:
        return self._name

    def build_command(self, prompt_file: Path) -> list[str]:
        return ["mock", str(prompt_file)]

    def execute(self, prompt_file: Path, timeout: int) -> tuple[str, int]:
        if self._call_count < len(self._outputs):
            output, exit_code = self._outputs[self._call_count]
        else:
            output, exit_code = self._outputs[-1]

        self._call_count += 1
        return (output, exit_code)


class TestOrchestrator:
    """Tests for Orchestrator."""

    @pytest.fixture
    def basic_config(self, tmp_path: Path) -> OrchestratorConfig:
        """Create a basic test configuration."""
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test Prompt")

        return OrchestratorConfig(
            phases=(
                PhaseConfig(id="phase-1", prompt=prompt, max_iterations=5),
            ),
            backend_name="mock",
            max_iterations=10,
            iteration_delay_seconds=0,  # No delay in tests
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )

    def test_detects_phase_complete(
        self, basic_config: OrchestratorConfig, tmp_path: Path
    ) -> None:
        """Orchestrator detects PHASE_COMPLETE signal."""
        backend = MockBackend([
            ("Working...", 0),
            ("Done!\nPHASE_COMPLETE: phase-1", 0),
        ])
        state_manager = FileStateManager(basic_config.state_dir)

        orchestrator = Orchestrator(
            config=basic_config,
            backend=backend,
            state_manager=state_manager,
        )

        exit_code = orchestrator.run()

        assert exit_code == 0  # All phases complete
        assert backend._call_count == 2

    def test_detects_loop_complete(
        self, basic_config: OrchestratorConfig, tmp_path: Path
    ) -> None:
        """Orchestrator detects LOOP_COMPLETE signal."""
        backend = MockBackend([
            ("Final result\nLOOP_COMPLETE", 0),
        ])
        state_manager = FileStateManager(basic_config.state_dir)

        orchestrator = Orchestrator(
            config=basic_config,
            backend=backend,
            state_manager=state_manager,
        )

        exit_code = orchestrator.run()

        assert exit_code == 0
        assert backend._call_count == 1

    def test_max_iterations_reached(
        self, basic_config: OrchestratorConfig, tmp_path: Path
    ) -> None:
        """Orchestrator stops at max iterations."""
        backend = MockBackend([("Still working...", 0)])  # Never completes
        state_manager = FileStateManager(basic_config.state_dir)

        # Config with max 3 iterations
        config = OrchestratorConfig(
            phases=(
                PhaseConfig(id="phase-1", prompt=basic_config.phases[0].prompt, max_iterations=3),
            ),
            backend_name="mock",
            iteration_delay_seconds=0,
            state_dir=basic_config.state_dir,
            logs_dir=basic_config.logs_dir,
        )

        orchestrator = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_manager,
        )

        exit_code = orchestrator.run()

        assert exit_code == 1  # Max iterations
        assert backend._call_count == 3

    def test_consecutive_errors_abort(
        self, basic_config: OrchestratorConfig, tmp_path: Path
    ) -> None:
        """Orchestrator aborts after 3 consecutive errors."""
        backend = MockBackend([("Error!", 1)])  # Always fails
        state_manager = FileStateManager(basic_config.state_dir)

        orchestrator = Orchestrator(
            config=basic_config,
            backend=backend,
            state_manager=state_manager,
        )

        exit_code = orchestrator.run()

        assert exit_code == 4  # Too many errors
        assert backend._call_count == 3

    def test_state_persisted_between_iterations(
        self, basic_config: OrchestratorConfig, tmp_path: Path
    ) -> None:
        """State is saved after each iteration."""
        backend = MockBackend([
            ("Working...", 0),
            ("PHASE_COMPLETE", 0),
        ])
        state_manager = FileStateManager(basic_config.state_dir)

        orchestrator = Orchestrator(
            config=basic_config,
            backend=backend,
            state_manager=state_manager,
        )

        orchestrator.run()

        # Load state and verify
        state = state_manager.load()
        assert state.phase_index == 1  # Moved to next phase

    def test_dry_run_validates(
        self, basic_config: OrchestratorConfig, tmp_path: Path
    ) -> None:
        """Dry run validates configuration."""
        backend = MockBackend()
        state_manager = FileStateManager(basic_config.state_dir)

        orchestrator = Orchestrator(
            config=basic_config,
            backend=backend,
            state_manager=state_manager,
        )

        errors = orchestrator.run_dry()

        assert len(errors) == 0  # Config is valid

    def test_dry_run_detects_missing_prompt(self, tmp_path: Path) -> None:
        """Dry run detects missing prompt files."""
        config = OrchestratorConfig(
            phases=(
                PhaseConfig(id="phase-1", prompt=tmp_path / "nonexistent.md"),
            ),
            backend_name="mock",
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )
        backend = MockBackend()
        state_manager = FileStateManager(config.state_dir)

        orchestrator = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_manager,
        )

        errors = orchestrator.run_dry()

        assert len(errors) == 1
        assert "not found" in errors[0]

    def test_callbacks_invoked(
        self, basic_config: OrchestratorConfig, tmp_path: Path
    ) -> None:
        """Callbacks are invoked at correct times."""
        backend = MockBackend([("PHASE_COMPLETE", 0)])
        state_manager = FileStateManager(basic_config.state_dir)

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
            state_manager=state_manager,
            on_iteration_start=on_start,
            on_iteration_end=on_end,
            on_phase_complete=on_phase,
        )

        orchestrator.run()

        assert iteration_starts == [1]
        assert len(iteration_ends) == 1
        assert phase_completes == ["phase-1"]

    def test_multi_phase_execution(self, tmp_path: Path) -> None:
        """Orchestrator executes multiple phases sequentially."""
        prompt1 = tmp_path / "phase1.md"
        prompt2 = tmp_path / "phase2.md"
        prompt1.write_text("# Phase 1")
        prompt2.write_text("# Phase 2")

        config = OrchestratorConfig(
            phases=(
                PhaseConfig(id="phase-1", prompt=prompt1, max_iterations=5),
                PhaseConfig(id="phase-2", prompt=prompt2, max_iterations=5),
            ),
            backend_name="mock",
            iteration_delay_seconds=0,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
        )

        backend = MockBackend([
            ("Phase 1 working...", 0),
            ("PHASE_COMPLETE", 0),  # End phase 1
            ("Phase 2 working...", 0),
            ("LOOP_COMPLETE", 0),   # End phase 2
        ])
        state_manager = FileStateManager(config.state_dir)

        orchestrator = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_manager,
        )

        exit_code = orchestrator.run()

        assert exit_code == 0
        assert backend._call_count == 4
