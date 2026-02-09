"""
State port - Contract for loop state persistence.

This Protocol defines how the application layer persists and
retrieves orchestrator state without knowing storage details.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class LoopState:
    """
    Current state of the orchestration loop.

    This is a simple data container - NOT a DDD Entity.
    It holds the minimal state needed for loop recovery.
    """

    phase_index: int
    """Index of the current phase in the phases list (0-based)."""

    iteration: int
    """Current iteration number within the phase (1-based)."""

    consecutive_errors: int = 0
    """Number of consecutive backend errors."""


class StatePort(Protocol):
    """
    Contract for state persistence.

    Implementations handle the details of where and how
    state is stored (files, database, etc.).
    """

    def load(self) -> LoopState:
        """
        Load state from storage.

        Returns:
            Current state, or default state if not found.
        """
        ...

    def save(self, state: LoopState) -> None:
        """
        Persist state to storage atomically.

        Args:
            state: The state to persist.

        Raises:
            IOError: If state cannot be written.
        """
        ...

    def reset(self) -> None:
        """
        Reset state to initial values.

        Used when starting fresh or after completing all phases.
        """
        ...
