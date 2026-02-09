"""
Logging port - Contract for iteration logging.

Defines how the application layer logs iteration results
without knowing storage details.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from ralph.ports.config import PhaseConfig


class IterationLogPort(Protocol):
    """
    Contract for iteration logging.

    Implementations handle where and how iteration logs are stored.
    """

    def log_iteration(
        self,
        *,
        phase: PhaseConfig,
        iteration: int,
        backend_name: str,
        command: list[str],
        output: str,
        exit_code: int,
        duration: float,
        signals: list[str],
    ) -> Path | None:
        """
        Write an iteration log entry.

        Returns:
            Path to the log file, or None if logging failed.
        """
        ...

    def rotate_logs(self) -> None:
        """Remove old log files exceeding the configured maximum."""
        ...
