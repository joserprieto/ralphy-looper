"""
Ralph Loop Orchestrator - AI coding assistant loop orchestrator.

A pragmatic Clean Architecture implementation for running
AI coding assistants (Claude, Gemini, etc.) in automated loops.
"""

from __future__ import annotations

from ralph.adapters.state import FileStateManager
from ralph.app.orchestrator import Orchestrator
from ralph.ports.errors import ErrorKind
from ralph.ports.status import HealthStatus, LoopPhaseState, LoopStatus

__all__ = [
    "ErrorKind",
    "FileStateManager",
    "HealthStatus",
    "LoopPhaseState",
    "LoopStatus",
    "Orchestrator",
]

__version__ = "0.7.0"
