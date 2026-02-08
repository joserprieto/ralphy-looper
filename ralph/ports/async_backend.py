"""
Async backend port — Contract for async LLM backend execution.

Mirrors BackendPort but with async execute method for
non-blocking subprocess management via asyncio.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol


class AsyncBackendPort(Protocol):
    """
    Contract for async LLM backend execution.

    Same interface as BackendPort but with async execute.
    Implementations use asyncio.create_subprocess_exec.
    """

    @property
    def name(self) -> str:
        """Return the backend identifier."""
        ...

    def build_command(self, prompt_file: Path) -> list[str]:
        """Build the command list for subprocess execution."""
        ...

    async def execute(self, prompt_file: Path, timeout: int) -> tuple[str, int]:
        """
        Execute the backend asynchronously.

        Returns:
            Tuple of (output, exit_code).
            Special exit codes: -1 timeout, -2 not found.
        """
        ...
