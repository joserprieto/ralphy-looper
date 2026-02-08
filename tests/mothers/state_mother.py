"""
StateMother — Fake state persistence for testing.
"""

from __future__ import annotations

from ralph.ports.state import LoopState


class FakeStateManager:
    """
    Fake state manager for testing.

    Stores state in memory. Satisfies StatePort protocol via structural typing.
    """

    def __init__(self, initial_state: LoopState | None = None) -> None:
        self._state = initial_state or LoopState(phase_index=0, iteration=1)
        self._save_count = 0

    def load(self) -> LoopState:
        return self._state

    def save(self, state: LoopState) -> None:
        self._state = state
        self._save_count += 1

    def reset(self) -> None:
        self._state = LoopState(phase_index=0, iteration=1)

    @property
    def save_count(self) -> int:
        return self._save_count

    @property
    def current_state(self) -> LoopState:
        return self._state


class StateMother:
    """Factory methods for state test objects."""

    @staticmethod
    def default() -> LoopState:
        """Create default initial state."""
        return LoopState(phase_index=0, iteration=1)

    @staticmethod
    def at_phase(phase_index: int, iteration: int = 1) -> LoopState:
        """Create state at a specific phase and iteration."""
        return LoopState(phase_index=phase_index, iteration=iteration)

    @staticmethod
    def with_errors(consecutive_errors: int = 2) -> LoopState:
        """Create state with consecutive errors."""
        return LoopState(phase_index=0, iteration=1, consecutive_errors=consecutive_errors)

    @staticmethod
    def fake_manager(initial_state: LoopState | None = None) -> FakeStateManager:
        """Create a fake state manager."""
        return FakeStateManager(initial_state)
