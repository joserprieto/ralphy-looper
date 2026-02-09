"""
Status port — Types for health and loop status reporting.

Used by Orchestrator to communicate loop state
to external observers (CLI, dashboard, callbacks).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class HealthStatus(Enum):
    """Health state of the orchestration loop."""

    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class LoopPhaseState(Enum):
    """Phase state within the orchestration loop."""

    IDLE = "idle"
    EXECUTING = "executing"
    VERIFYING = "verifying"
    COMPLETED = "completed"
    ERROR = "error"


@dataclass(frozen=True)
class LoopStatus:
    """
    Immutable snapshot of the current loop state.

    Used for status callbacks — provides a read-only view
    of what the orchestrator is doing at any given moment.
    """

    phase: str = ""
    iteration: int = 0
    state: LoopPhaseState = LoopPhaseState.IDLE
    health: HealthStatus = HealthStatus.UNKNOWN
    output_preview: str = ""
    elapsed_seconds: float = 0.0
    consecutive_errors: int = 0
    error_kind: str | None = None
    """Semantic error classification (from ErrorKind enum value)."""
