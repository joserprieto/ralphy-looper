"""
Tests for LoopStatus, HealthStatus and LoopPhaseState models.

TDD: These tests were written BEFORE the implementation.
"""

from __future__ import annotations

import pytest

from ralph.ports.status import HealthStatus, LoopPhaseState, LoopStatus


class TestHealthStatus:
    def test_health_status_enum_values(self) -> None:
        assert HealthStatus.HEALTHY.value == "healthy"
        assert HealthStatus.UNHEALTHY.value == "unhealthy"
        assert HealthStatus.UNKNOWN.value == "unknown"

    def test_health_status_members(self) -> None:
        assert len(HealthStatus) == 3


class TestLoopPhaseState:
    def test_loop_phase_state_enum_values(self) -> None:
        assert LoopPhaseState.IDLE.value == "idle"
        assert LoopPhaseState.EXECUTING.value == "executing"
        assert LoopPhaseState.VERIFYING.value == "verifying"
        assert LoopPhaseState.COMPLETED.value == "completed"
        assert LoopPhaseState.ERROR.value == "error"

    def test_loop_phase_state_members(self) -> None:
        assert len(LoopPhaseState) == 5


class TestLoopStatus:
    def test_loop_status_defaults(self) -> None:
        status = LoopStatus()
        assert status.phase == ""
        assert status.iteration == 0
        assert status.state == LoopPhaseState.IDLE
        assert status.health == HealthStatus.UNKNOWN
        assert status.output_preview == ""
        assert status.elapsed_seconds == 0.0
        assert status.consecutive_errors == 0

    def test_loop_status_uses_enum(self) -> None:
        status = LoopStatus()
        assert status.state is LoopPhaseState.IDLE

    def test_loop_status_with_enum_state(self) -> None:
        status = LoopStatus(state=LoopPhaseState.EXECUTING)
        assert status.state is LoopPhaseState.EXECUTING

    def test_loop_status_frozen(self) -> None:
        status = LoopStatus()
        with pytest.raises(AttributeError):
            status.phase = "modified"  # type: ignore[misc]

    def test_loop_status_with_all_values(self) -> None:
        status = LoopStatus(
            phase="phase-01",
            iteration=5,
            state=LoopPhaseState.EXECUTING,
            health=HealthStatus.HEALTHY,
            output_preview="Running tests...",
            elapsed_seconds=42.5,
            consecutive_errors=1,
        )
        assert status.phase == "phase-01"
        assert status.iteration == 5
        assert status.state == LoopPhaseState.EXECUTING
        assert status.health == HealthStatus.HEALTHY
        assert status.output_preview == "Running tests..."
        assert status.elapsed_seconds == 42.5
        assert status.consecutive_errors == 1
