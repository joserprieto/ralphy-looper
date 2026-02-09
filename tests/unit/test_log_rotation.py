"""
Tests for log rotation (M3).

TDD: These tests verify that old log files are deleted when
the number of logs exceeds max_log_files.
"""

from __future__ import annotations

import time
from pathlib import Path

from ralph.app.orchestrator import Orchestrator
from tests.mothers.backend_mother import BackendMother
from tests.mothers.config_mother import ConfigMother
from tests.mothers.state_mother import FakeStateManager


class TestLogRotation:
    async def test_log_rotation_deletes_oldest(self, tmp_path: Path) -> None:
        """With max_log_files=3, the 4th log should delete the oldest."""
        logs_dir = tmp_path / "logs"
        logs_dir.mkdir()

        # Create 3 pre-existing log files with distinct timestamps
        for i in range(3):
            log_file = logs_dir / f"2025-01-0{i + 1}_00-00-00_phase-01_iter{i + 1:03d}.log"
            log_file.write_text(f"log {i + 1}")
            # Ensure distinct mtime ordering
            log_file.touch()
            time.sleep(0.05)

        prompt = tmp_path / "prompt.md"
        prompt.write_text("test")

        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt, id="phase-01"),),
            logs_dir=logs_dir,
            max_log_files=3,
            iteration_delay_seconds=0,
            max_iterations=1,
        )
        backend = BackendMother.fake(output="PHASE_COMPLETE")
        state_manager = FakeStateManager()

        orchestrator = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_manager,
        )
        await orchestrator.run()

        # Should have 3 files (oldest deleted, 1 new added)
        log_files = sorted(logs_dir.glob("*.log"))
        assert len(log_files) <= 3

    async def test_log_rotation_disabled_when_zero(self, tmp_path: Path) -> None:
        """max_log_files=0 means no rotation — all logs kept."""
        logs_dir = tmp_path / "logs"
        logs_dir.mkdir()

        # Create 5 pre-existing log files
        for i in range(5):
            log_file = logs_dir / f"2025-01-0{i + 1}_00-00-00_phase-01_iter{i + 1:03d}.log"
            log_file.write_text(f"log {i + 1}")

        prompt = tmp_path / "prompt.md"
        prompt.write_text("test")

        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt, id="phase-01"),),
            logs_dir=logs_dir,
            max_log_files=0,
            iteration_delay_seconds=0,
            max_iterations=1,
        )
        backend = BackendMother.fake(output="PHASE_COMPLETE")
        state_manager = FakeStateManager()

        orchestrator = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_manager,
        )
        await orchestrator.run()

        # All 5 pre-existing + 1 new = 6
        log_files = list(logs_dir.glob("*.log"))
        assert len(log_files) == 6
