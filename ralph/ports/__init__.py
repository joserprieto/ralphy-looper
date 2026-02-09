"""
Ports layer - Contract definitions for the Ralph Orchestrator.

Ports define the interfaces (Protocols) that the application layer uses
to interact with the external world. Adapters implement these contracts.
"""

from __future__ import annotations

from ralph.ports.backend import BackendPort
from ralph.ports.config import ConfigPort, OrchestratorConfig, PhaseConfig
from ralph.ports.errors import ErrorKind, classify_exit_code
from ralph.ports.state import LoopState, StatePort
from ralph.ports.status import HealthStatus, LoopPhaseState, LoopStatus
from ralph.ports.verification import VerificationPort, VerificationResult

__all__ = [
    "BackendPort",
    "ConfigPort",
    "ErrorKind",
    "HealthStatus",
    "LoopPhaseState",
    "LoopState",
    "LoopStatus",
    "OrchestratorConfig",
    "PhaseConfig",
    "StatePort",
    "VerificationPort",
    "VerificationResult",
    "classify_exit_code",
]
