"""
Logging port - Contract for iteration logging.

Defines how the application layer logs iteration results
without knowing storage details.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from ralph.ports.config import PhaseConfig

if TYPE_CHECKING:
    from ralph.ports.execution import ExecutionMetadata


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
        execution_metadata: ExecutionMetadata | None = None,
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
    execution_metadata: ExecutionMetadata | None = None,
) -> str:
    """Build structured log file content."""
    result = f"""================================================================================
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

    if execution_metadata is not None:
        model = execution_metadata.model or "N/A"
        cost = (
            f"${execution_metadata.cost_usd:.2f}"
            if execution_metadata.cost_usd is not None
            else "N/A"
        )
        duration_api = (
            f"{execution_metadata.duration_api_ms}ms"
            if execution_metadata.duration_api_ms is not None
            else "N/A"
        )
        turns = (
            str(execution_metadata.num_turns) if execution_metadata.num_turns is not None else "N/A"
        )
        tools = ", ".join(execution_metadata.tool_uses) if execution_metadata.tool_uses else "None"

        result += f"""
================================================================================
[EXECUTION METADATA]
Model:         {model}
Tokens:        {execution_metadata.input_tokens} in / {execution_metadata.output_tokens} out
Cost:          {cost}
API Duration:  {duration_api}
Turns:         {turns}
Tools Used:    {tools}
================================================================================
"""

    return result
