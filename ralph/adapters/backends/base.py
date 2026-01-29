"""
Base backend - Shared implementation for LLM backends.

This module contains common code shared by all backend implementations.
It is NOT a port - it's an implementation detail of the adapters layer.
"""

from __future__ import annotations

import subprocess
from pathlib import Path


class BaseBackend:
    """
    Base class with shared backend functionality.

    Subclasses must set:
    - _name: Backend identifier
    - _default_command: Default executable name
    - _default_flags: Default command-line flags
    - _default_prompt_mode: Default prompt passing mode
    """

    _name: str
    _default_command: str
    _default_flags: tuple[str, ...]
    _default_prompt_mode: str

    def __init__(
        self,
        *,
        command: str | None = None,
        flags: tuple[str, ...] | None = None,
        prompt_mode: str | None = None,
    ) -> None:
        """
        Initialize backend with optional overrides.

        Args:
            command: Override the default command.
            flags: Override the default flags (empty = use defaults).
            prompt_mode: Override the default prompt mode.
        """
        self._command = command if command is not None else self._default_command
        self._flags = flags if flags is not None else self._default_flags
        self._prompt_mode = prompt_mode if prompt_mode is not None else self._default_prompt_mode

    @property
    def name(self) -> str:
        """Return the backend identifier."""
        return self._name

    def build_command(self, prompt_file: Path) -> list[str]:
        """Build the command list for subprocess execution."""
        cmd = [self._command, *self._flags]

        if self._prompt_mode == "file":
            cmd.append(str(prompt_file))

        return cmd

    def execute(self, prompt_file: Path, timeout: int) -> tuple[str, int]:
        """Execute the backend and return (output, exit_code)."""
        cmd = self.build_command(prompt_file)

        # Prepare stdin for stdin mode
        stdin_input: str | None = None
        if self._prompt_mode == "stdin":
            stdin_input = prompt_file.read_text()

        try:
            result = subprocess.run(
                cmd,
                input=stdin_input,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=Path.cwd(),
            )
            return (result.stdout + result.stderr, result.returncode)
        except subprocess.TimeoutExpired:
            return (f"[Ralph] Timeout after {timeout}s", -1)
        except FileNotFoundError:
            return (f"[Ralph] Backend not found: {self._command}", -2)
