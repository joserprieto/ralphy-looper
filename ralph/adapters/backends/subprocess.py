"""
Subprocess backend — Composition-based LLM backend execution.

Single backend class that delegates output processing to an optional
line processor strategy. Replaces the old BaseBackend/Mixin hierarchy.

ADR-018: Composition over inheritance for backends.
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ralph.ports.backend import StreamProcessor
    from ralph.ports.execution import ExecutionMetadata

MAX_OUTPUT_BYTES: int = 10_485_760  # 10 MB


class SubprocessBackend:
    """
    Backend that executes an LLM CLI tool as a subprocess.

    Configuration is injected via constructor arguments instead of
    class-level attributes. Optional line_processor implements the
    Strategy pattern for output processing (e.g., Claude stream-json).
    """

    def __init__(
        self,
        *,
        name: str,
        command: str,
        flags: tuple[str, ...],
        prompt_mode: str,
        line_processor: StreamProcessor | None = None,
    ) -> None:
        self._name = name
        self._command = command
        self._flags = flags
        self._prompt_mode = prompt_mode
        self._line_processor = line_processor

    @property
    def name(self) -> str:
        """Return the backend identifier."""
        return self._name

    @property
    def execution_metadata(self) -> ExecutionMetadata | None:
        """Return metadata from the last execution, if a processor is set."""
        if self._line_processor is not None:
            return self._line_processor.execution_metadata
        return None

    def build_command(self, prompt_file: Path) -> list[str]:
        """Build the command list for subprocess execution."""
        cmd = [self._command, *self._flags]

        if self._line_processor is not None:
            extra = list(self._line_processor.extra_flags())
            if self._prompt_mode == "file":
                cmd = cmd + extra + [str(prompt_file)]
                return cmd
            return cmd + extra

        if self._prompt_mode == "file":
            cmd.append(str(prompt_file))
        return cmd

    async def execute(
        self,
        prompt_file: Path,
        timeout: int,
        *,
        on_output: Callable[[str], None] | None = None,
    ) -> tuple[str, int]:
        """Execute the backend asynchronously and return (output, exit_code)."""
        if self._line_processor is not None:
            self._line_processor.reset()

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

            if stdin_input and process.stdin is not None:
                try:
                    process.stdin.write(stdin_input)
                    await process.stdin.drain()
                except ConnectionError:
                    pass  # subprocess exited before consuming all stdin
                with contextlib.suppress(OSError):
                    process.stdin.close()

            stdout_chunks: list[str] = []
            processor = self._line_processor

            async def _read_stdout() -> None:
                assert process is not None and process.stdout is not None  # noqa: S101
                async for raw_line in process.stdout:
                    line = raw_line.decode(errors="replace")
                    display = processor.process_line(line) if processor is not None else line
                    if display:
                        stdout_chunks.append(display)
                        if on_output is not None:
                            with contextlib.suppress(Exception):
                                on_output(display)

            await asyncio.wait_for(_read_stdout(), timeout=timeout)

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
        """Terminate gracefully: SIGTERM -> wait 5s -> SIGKILL."""
        try:
            process.terminate()
            await asyncio.wait_for(process.wait(), timeout=5.0)
        except TimeoutError:
            process.kill()
            await process.wait()
        except ProcessLookupError:
            pass
