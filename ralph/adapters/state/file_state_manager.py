"""
State management - File-based state persistence.

Implements the StatePort contract using a single JSON file.
State is persisted atomically to ensure recoverability.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from ralph.ports.state import LoopState


class FileStateManager:
    """
    File-based state persistence.

    Stores state in a single JSON file (state.json) containing:
    - phase_index: Current phase index (0-based)
    - iteration: Current iteration number (1-based)
    - consecutive_errors: Number of consecutive backend errors

    Uses atomic writes (temp file + rename) for crash safety.
    Supports backward compatibility with legacy text files.
    """

    def __init__(self, state_dir: Path) -> None:
        """
        Initialize state manager.

        Args:
            state_dir: Directory for state files.
        """
        self._state_dir = state_dir
        self._json_file = state_dir / "state.json"
        # Legacy paths for backward compatibility
        self._phase_file = state_dir / "phase_index.txt"
        self._iteration_file = state_dir / "iteration.txt"

    def load(self) -> LoopState:
        """Load state from disk, returning defaults if files don't exist."""
        # Prefer new JSON format
        if self._json_file.exists():
            return self._load_json()

        # Fallback to legacy text files
        if self._phase_file.exists() or self._iteration_file.exists():
            return self._load_legacy()

        # Defaults
        return LoopState(phase_index=0, iteration=1, consecutive_errors=0)

    def save(self, state: LoopState) -> None:
        """Persist state atomically using single JSON file."""
        self._state_dir.mkdir(parents=True, exist_ok=True)

        data = {
            "phase_index": state.phase_index,
            "iteration": state.iteration,
            "consecutive_errors": state.consecutive_errors,
        }
        self._atomic_write(self._json_file, json.dumps(data))

    def reset(self) -> None:
        """Reset state to initial values."""
        self.save(LoopState(phase_index=0, iteration=1))

    def _load_json(self) -> LoopState:
        """Load state from JSON file."""
        try:
            data = json.loads(self._json_file.read_text())
            return LoopState(
                phase_index=data.get("phase_index", 0),
                iteration=data.get("iteration", 1),
                consecutive_errors=data.get("consecutive_errors", 0),
            )
        except (json.JSONDecodeError, OSError, KeyError):
            return LoopState(phase_index=0, iteration=1, consecutive_errors=0)

    def _load_legacy(self) -> LoopState:
        """Load state from legacy text files (backward compatibility)."""
        phase_index = self._read_int(self._phase_file, default=0)
        iteration = self._read_int(self._iteration_file, default=1)

        return LoopState(
            phase_index=phase_index,
            iteration=iteration,
            consecutive_errors=0,  # Not stored in legacy format
        )

    def _read_int(self, path: Path, default: int) -> int:
        """Read integer from file, returning default if not found or invalid."""
        if not path.exists():
            return default

        try:
            content = path.read_text().strip()
            return int(content) if content else default
        except (ValueError, OSError):
            return default

    def _atomic_write(self, path: Path, content: str) -> None:
        """Write content atomically using temp file + rename."""
        tmp = path.with_suffix(".tmp")
        tmp.write_text(content + "\n")
        os.replace(tmp, path)  # Atomic on all platforms
