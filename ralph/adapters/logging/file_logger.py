"""
File-based iteration logger.

Writes iteration logs to disk with rotation.
Extracted from Orchestrator (H4).
"""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from ralph.ports.config import PhaseConfig
from ralph.ports.logging import format_log_content

if TYPE_CHECKING:
    from ralph.ports.execution import ExecutionMetadata


class FileIterationLogger:
    """
    File-based iteration logger.

    Writes structured log files to the logs directory
    and rotates old files to stay within the configured limit.
    """

    def __init__(self, logs_dir: Path, max_log_files: int, backend_name: str) -> None:
        self._logs_dir = logs_dir
        self._max_log_files = max_log_files
        self._backend_name = backend_name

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
        """Write iteration log and return log file path."""
        self._logs_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now(tz=UTC)
        filename = f"{timestamp.strftime('%Y-%m-%d_%H-%M-%S')}_{phase.id}_iter{iteration:03d}.log"
        log_path = self._logs_dir / filename

        content = format_log_content(
            header="RALPH LOOP - ITERATION LOG",
            timestamp_iso=timestamp.isoformat(),
            phase_id=phase.id,
            iteration=iteration,
            backend_name=backend_name,
            command_str=" ".join(command),
            output=output,
            exit_code=exit_code,
            duration=duration,
            signals=signals,
            execution_metadata=execution_metadata,
        )

        try:
            log_path.write_text(content)
        except OSError as e:
            print(f"[Ralph] Warning: Failed to write log: {e}", file=sys.stderr)
            return None

        self.rotate_logs()
        return log_path

    def rotate_logs(self) -> None:
        """Delete oldest log files if count exceeds max_log_files."""
        if self._max_log_files <= 0:
            return

        log_files = sorted(self._logs_dir.glob("*.log"), key=lambda p: p.stat().st_mtime)
        while len(log_files) > self._max_log_files:
            oldest = log_files.pop(0)
            oldest.unlink(missing_ok=True)
