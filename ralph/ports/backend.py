"""
Backend port — Contract for LLM backend execution.

This Protocol defines how the application layer interacts with
AI coding assistants (Claude, Gemini, etc.) without knowing
implementation details. All backends are async-native.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Protocol

OutputCallback = Callable[[str], None]


class BackendPort(Protocol):
    """
    Contract for LLM backend execution.

    Implementations must provide:
    - A name property identifying the backend
    - Command building for subprocess execution
    - Async execution with timeout handling
    """

    @property
    def name(self) -> str:
        """Return the backend identifier (e.g., 'claude', 'gemini')."""
        ...

    def build_command(self, prompt_file: Path) -> list[str]:
        """Build the command list for subprocess execution."""
        ...

    async def execute(
        self,
        prompt_file: Path,
        timeout: int,
        *,
        on_output: OutputCallback | None = None,
    ) -> tuple[str, int]:
        """
        Execute the backend asynchronously.

        Args:
            prompt_file: Path to the prompt file.
            timeout: Maximum execution time in seconds.
            on_output: Optional callback invoked with each line of stdout.

        Returns:
            Tuple of (combined stdout+stderr output, exit code).
            Special exit codes:
                -1: Timeout exceeded
                -2: Backend command not found
                -3: Cancelled
        """
        ...
