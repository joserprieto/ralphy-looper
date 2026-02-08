"""
Backend mixin — Shared logic for sync and async backends.

Extracts common __init__, name, and build_command to avoid
duplication between BaseBackend and AsyncBaseBackend (ADR-009).
"""

from __future__ import annotations

from pathlib import Path


class _BackendMixin:
    """
    Shared backend functionality.

    Subclasses must set class-level:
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
