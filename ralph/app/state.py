"""
State management - File-based state persistence.

Implements the StatePort contract using simple text files.
State is persisted atomically to ensure recoverability.
"""

from __future__ import annotations

from pathlib import Path

from ralph.ports.state import LoopState


class FileStateManager:
    """
    File-based state persistence.

    Stores state in simple text files:
    - phase_index.txt: Current phase index (0-based)
    - iteration.txt: Current iteration number (1-based)

    Uses atomic writes (temp file + rename) for crash safety.
    """

    def __init__(self, state_dir: Path) -> None:
        """
        Initialize state manager.

        Args:
            state_dir: Directory for state files.
        """
        self._state_dir = state_dir
        self._phase_file = state_dir / "phase_index.txt"
        self._iteration_file = state_dir / "iteration.txt"

    def load(self) -> LoopState:
        """Load state from disk, returning defaults if files don't exist."""
        phase_index = self._read_int(self._phase_file, default=0)
        iteration = self._read_int(self._iteration_file, default=1)

        return LoopState(
            phase_index=phase_index,
            iteration=iteration,
            consecutive_errors=0,  # Not persisted, reset on restart
        )

    def save(self, state: LoopState) -> None:
        """Persist state atomically using temp file + rename."""
        self._state_dir.mkdir(parents=True, exist_ok=True)

        self._atomic_write(self._phase_file, str(state.phase_index))
        self._atomic_write(self._iteration_file, str(state.iteration))

    def reset(self) -> None:
        """Reset state to initial values."""
        self.save(LoopState(phase_index=0, iteration=1))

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
        tmp.rename(path)  # Atomic on POSIX
