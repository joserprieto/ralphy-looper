"""
Unit tests for state management.

Tests FileStateManager with various scenarios including
crash recovery and edge cases.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.app.state import FileStateManager
from ralph.ports.state import LoopState


class TestFileStateManager:
    """Tests for FileStateManager."""

    def test_load_default_state(self, tmp_state_dir: Path) -> None:
        """Load returns default state when no files exist."""
        manager = FileStateManager(tmp_state_dir)
        state = manager.load()

        assert state.phase_index == 0
        assert state.iteration == 1
        assert state.consecutive_errors == 0

    def test_save_and_load(self, tmp_state_dir: Path) -> None:
        """State persists correctly through save/load cycle."""
        manager = FileStateManager(tmp_state_dir)

        # Save state
        state = LoopState(phase_index=2, iteration=5, consecutive_errors=1)
        manager.save(state)

        # Load state
        loaded = manager.load()

        assert loaded.phase_index == 2
        assert loaded.iteration == 5
        # Note: consecutive_errors is not persisted
        assert loaded.consecutive_errors == 0

    def test_reset(self, tmp_state_dir: Path) -> None:
        """Reset returns state to initial values."""
        manager = FileStateManager(tmp_state_dir)

        # Set non-default state
        manager.save(LoopState(phase_index=3, iteration=10))

        # Reset
        manager.reset()

        # Load and verify
        state = manager.load()
        assert state.phase_index == 0
        assert state.iteration == 1

    def test_creates_directory(self, tmp_path: Path) -> None:
        """Save creates state directory if it doesn't exist."""
        state_dir = tmp_path / "new_state_dir"
        assert not state_dir.exists()

        manager = FileStateManager(state_dir)
        manager.save(LoopState(phase_index=1, iteration=2))

        assert state_dir.exists()
        assert (state_dir / "phase_index.txt").exists()
        assert (state_dir / "iteration.txt").exists()

    def test_handles_corrupted_files(self, tmp_state_dir: Path) -> None:
        """Load handles corrupted state files gracefully."""
        manager = FileStateManager(tmp_state_dir)

        # Write invalid content
        (tmp_state_dir / "phase_index.txt").write_text("not a number")
        (tmp_state_dir / "iteration.txt").write_text("")

        # Should return defaults instead of crashing
        state = manager.load()
        assert state.phase_index == 0
        assert state.iteration == 1

    def test_atomic_write(self, tmp_state_dir: Path) -> None:
        """Atomic write doesn't leave temp files."""
        manager = FileStateManager(tmp_state_dir)
        manager.save(LoopState(phase_index=1, iteration=2))

        # Check no .tmp files remain
        tmp_files = list(tmp_state_dir.glob("*.tmp"))
        assert len(tmp_files) == 0
