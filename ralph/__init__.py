"""
Ralph Loop Orchestrator - AI coding assistant loop orchestrator.

A pragmatic hexagonal architecture implementation for running
AI coding assistants (Claude, Gemini, etc.) in automated loops.
"""

from __future__ import annotations

from ralph.app.orchestrator import Orchestrator
from ralph.app.state import FileStateManager

__all__ = [
    "Orchestrator",
    "FileStateManager",
]

__version__ = "0.3.0"
