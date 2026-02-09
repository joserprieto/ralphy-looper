"""
Unit tests for state management.

Tests FileStateManager with various scenarios including
crash recovery, JSON state format, and edge cases.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ralph.adapters.state import FileStateManager
from ralph.ports.state import LoopState


class TestLoopState:
    """Tests for LoopState dataclass."""

    def test_loop_state_is_frozen(self) -> None:
        """LoopState should be immutable (frozen=True)."""
        state = LoopState(phase_index=0, iteration=1)
        with pytest.raises(AttributeError):
            state.phase_index = 5  # type: ignore[misc]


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
        assert loaded.consecutive_errors == 1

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
        assert (state_dir / "state.json").exists()

    def test_handles_corrupted_files(self, tmp_state_dir: Path) -> None:
        """Load handles corrupted state files gracefully."""
        manager = FileStateManager(tmp_state_dir)

        # Write invalid JSON
        (tmp_state_dir / "state.json").write_text("not valid json{{{")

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

    def test_save_writes_single_json_file(self, tmp_state_dir: Path) -> None:
        """Save writes a single state.json with all fields."""
        manager = FileStateManager(tmp_state_dir)
        manager.save(LoopState(phase_index=2, iteration=5, consecutive_errors=1))

        json_path = tmp_state_dir / "state.json"
        assert json_path.exists()

        data = json.loads(json_path.read_text())
        assert data["phase_index"] == 2
        assert data["iteration"] == 5
        assert data["consecutive_errors"] == 1

    def test_load_from_json_file(self, tmp_state_dir: Path) -> None:
        """Load reads all fields from state.json including consecutive_errors."""
        json_path = tmp_state_dir / "state.json"
        json_path.write_text(
            json.dumps(
                {
                    "phase_index": 3,
                    "iteration": 7,
                    "consecutive_errors": 2,
                }
            )
        )

        manager = FileStateManager(tmp_state_dir)
        state = manager.load()

        assert state.phase_index == 3
        assert state.iteration == 7
        assert state.consecutive_errors == 2

    def test_backwards_compat_loads_old_format(self, tmp_state_dir: Path) -> None:
        """Legacy phase_index.txt + iteration.txt files are still loaded."""
        (tmp_state_dir / "phase_index.txt").write_text("2\n")
        (tmp_state_dir / "iteration.txt").write_text("4\n")

        manager = FileStateManager(tmp_state_dir)
        state = manager.load()

        assert state.phase_index == 2
        assert state.iteration == 4
        assert state.consecutive_errors == 0  # Not in legacy format

    def test_new_format_preferred_over_legacy(self, tmp_state_dir: Path) -> None:
        """state.json takes priority over legacy text files."""
        # Write legacy files
        (tmp_state_dir / "phase_index.txt").write_text("1\n")
        (tmp_state_dir / "iteration.txt").write_text("2\n")

        # Write new format with different values
        json_path = tmp_state_dir / "state.json"
        json_path.write_text(
            json.dumps(
                {
                    "phase_index": 5,
                    "iteration": 10,
                    "consecutive_errors": 3,
                }
            )
        )

        manager = FileStateManager(tmp_state_dir)
        state = manager.load()

        assert state.phase_index == 5
        assert state.iteration == 10
        assert state.consecutive_errors == 3

    def test_no_tmp_files_after_save(self, tmp_state_dir: Path) -> None:
        """No residual .tmp files after save."""
        manager = FileStateManager(tmp_state_dir)
        manager.save(LoopState(phase_index=1, iteration=2))
        manager.save(LoopState(phase_index=1, iteration=3))

        tmp_files = list(tmp_state_dir.glob("*.tmp"))
        assert len(tmp_files) == 0

    def test_atomic_write_uses_os_replace(self, tmp_state_dir: Path, monkeypatch: object) -> None:
        """_atomic_write must use os.replace (cross-platform) instead of Path.rename."""
        import os
        from unittest.mock import MagicMock

        mock_replace = MagicMock(side_effect=os.replace)
        monkeypatch.setattr(os, "replace", mock_replace)  # type: ignore[attr-defined]

        manager = FileStateManager(tmp_state_dir)
        manager.save(LoopState(phase_index=1, iteration=2))

        mock_replace.assert_called_once()
