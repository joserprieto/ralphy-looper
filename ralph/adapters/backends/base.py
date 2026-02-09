"""
Base backend — Shared async implementation for LLM backends.

Uses asyncio.create_subprocess_exec for non-blocking execution.
Inherits shared logic from _BackendMixin (ADR-009).
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from ralph.adapters.backends._mixin import _BackendMixin


class BaseBackend(_BackendMixin):
    """
    Base class for backend implementations.

    Subclasses must set _name, _default_command, _default_flags,
    _default_prompt_mode (inherited from _BackendMixin).
    """

    async def execute(self, prompt_file: Path, timeout: int) -> tuple[str, int]:
        """Execute the backend asynchronously and return (output, exit_code)."""
        cmd = self.build_command(prompt_file)

        stdin_input: bytes | None = None
        if self._prompt_mode == "stdin":
            stdin_input = await asyncio.to_thread(prompt_file.read_bytes)

        process: asyncio.subprocess.Process | None = None
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.PIPE if stdin_input else None,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                start_new_session=True,
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(input=stdin_input),
                timeout=timeout,
            )

            output = (stdout or b"").decode() + (stderr or b"").decode()
            return (output, process.returncode or 0)

        except asyncio.CancelledError:
            if process is not None:
                await self._graceful_kill(process)
            return ("[Ralph] Cancelled", -3)

        except asyncio.TimeoutError:
            if process is not None:
                await self._graceful_kill(process)
            return (f"[Ralph] Timeout after {timeout}s", -1)

        except FileNotFoundError:
            return (f"[Ralph] Backend not found: {self._command}", -2)

    @staticmethod
    async def _graceful_kill(process: asyncio.subprocess.Process) -> None:
        """Terminate gracefully: SIGTERM → wait 5s → SIGKILL."""
        try:
            process.terminate()
            await asyncio.wait_for(process.wait(), timeout=5.0)
        except asyncio.TimeoutError:
            process.kill()
            await process.wait()
        except ProcessLookupError:
            pass
