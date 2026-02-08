"""
Base backend — Shared implementation for sync LLM backends.

Inherits shared logic from _BackendMixin (ADR-009).
Only adds the sync execute() method.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from ralph.adapters.backends._mixin import _BackendMixin


class BaseBackend(_BackendMixin):
    """
    Base class with shared backend functionality.

    Subclasses must set:
    - _name: Backend identifier
    - _default_command: Default executable name
    - _default_flags: Default command-line flags
    - _default_prompt_mode: Default prompt passing mode
    """

    def execute(self, prompt_file: Path, timeout: int) -> tuple[str, int]:
        """Execute the backend and return (output, exit_code)."""
        cmd = self.build_command(prompt_file)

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
                start_new_session=True,
            )
            return (result.stdout + result.stderr, result.returncode)
        except subprocess.TimeoutExpired:
            return (f"[Ralph] Timeout after {timeout}s", -1)
        except FileNotFoundError:
            return (f"[Ralph] Backend not found: {self._command}", -2)
