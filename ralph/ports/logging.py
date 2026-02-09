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


def format_log_content(
    *,
    header: str,
    timestamp_iso: str,
    phase_id: str,
    iteration: int,
    backend_name: str,
    command_str: str,
    output: str,
    exit_code: int,
    duration: float,
    signals: list[str],
) -> str:
    """Build structured log file content."""
    return f"""================================================================================
{header}
================================================================================
Timestamp:   {timestamp_iso}
Phase:       {phase_id}
Iteration:   {iteration}
Backend:     {backend_name}
Command:     {command_str}
================================================================================

[OUTPUT]
{output}

================================================================================
Exit Code:   {exit_code}
Duration:    {duration:.1f}s
Signals:     {", ".join(signals) if signals else "None"}
================================================================================
"""
