"""
State management - Backward compatibility shim.

FileStateManager has been moved to ralph.adapters.state.
This module re-exports it for backward compatibility.
"""

from __future__ import annotations

from ralph.adapters.state.file_state_manager import FileStateManager

__all__ = ["FileStateManager"]
