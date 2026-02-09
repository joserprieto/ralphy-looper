"""
Base backend — Shared async implementation for LLM backends.

Uses asyncio.create_subprocess_exec for non-blocking execution.
Inherits shared logic from _BackendMixin (ADR-009).
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Callable
from pathlib import Path

from ralph.adapters.backends._mixin import _BackendMixin

MAX_OUTPUT_BYTES: int = 10_485_760  # 10 MB


class BaseBackend(_BackendMixin):
    """
    Base class for backend implementations.

    Subclasses must set _name, _default_command, _default_flags,
    _default_prompt_mode (inherited from _BackendMixin).
    """

    async def execute(
        self,
        prompt_file: Path,
        timeout: int,
        *,
        on_output: Callable[[str], None] | None = None,
    ) -> tuple[str, int]:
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

            # Write stdin and close before reading stdout (avoids pipe deadlock)
            if stdin_input and process.stdin is not None:
                process.stdin.write(stdin_input)
                await process.stdin.drain()
                process.stdin.close()
                await process.stdin.wait_closed()

            # Stream stdout line-by-line with callback
            stdout_chunks: list[str] = []

            async def _read_stdout() -> None:
                assert process is not None and process.stdout is not None  # noqa: S101
                async for raw_line in process.stdout:
                    line = raw_line.decode(errors="replace")
                    stdout_chunks.append(line)
                    if on_output is not None:
                        with contextlib.suppress(Exception):
                            on_output(line)

            await asyncio.wait_for(_read_stdout(), timeout=timeout)

            # Read remaining stderr after stdout is drained
            stderr_data = b""
            if process.stderr is not None:
                stderr_data = await process.stderr.read()

            await process.wait()

            output = "".join(stdout_chunks) + stderr_data.decode(errors="replace")
            if len(output) > MAX_OUTPUT_BYTES:
                output = output[:MAX_OUTPUT_BYTES] + "\n[Ralph] Output truncated"
            return (output, process.returncode or 0)

        except asyncio.CancelledError:
            if process is not None:
                await self._graceful_kill(process)
            return ("[Ralph] Cancelled", -3)

        except TimeoutError:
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
        except TimeoutError:
            process.kill()
            await process.wait()
        except ProcessLookupError:
            pass
