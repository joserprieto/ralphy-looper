"""
Backend port - Contract for LLM backend execution.

This Protocol defines how the application layer interacts with
AI coding assistants (Claude, Gemini, etc.) without knowing
implementation details.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol


class BackendPort(Protocol):
    """
    Contract for LLM backend execution.

    Implementations must provide:
    - A name property identifying the backend
    - Command building for subprocess execution
    - Execution with timeout handling
    """

    @property
    def name(self) -> str:
        """Return the backend identifier (e.g., 'claude', 'gemini')."""
        ...

    def build_command(self, prompt_file: Path) -> list[str]:
        """
        Build the command list for subprocess execution.

        Args:
            prompt_file: Path to the prompt file to send to the backend.

        Returns:
            List of command arguments for subprocess.run().
        """
        ...

    def execute(self, prompt_file: Path, timeout: int) -> tuple[str, int]:
        """
        Execute the backend and return output.

        Args:
            prompt_file: Path to the prompt file.
            timeout: Maximum execution time in seconds.

        Returns:
            Tuple of (combined stdout+stderr output, exit code).
            Special exit codes:
                -1: Timeout exceeded
                -2: Backend command not found
        """
        ...
