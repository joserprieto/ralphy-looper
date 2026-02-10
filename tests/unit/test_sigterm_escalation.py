"""
Tests for SIGTERM escalation (M10).

TDD: These tests verify that on timeout/cancel, the backend
sends SIGTERM first, waits, then SIGKILL if the process doesn't exit.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from ralph.adapters.backends.subprocess import SubprocessBackend


class TestSigtermEscalation:
    async def test_timeout_sends_sigterm_first(self) -> None:
        """On timeout, terminate() should be called before kill()."""
        backend = SubprocessBackend(
            name="stub",
            command="stub",
            flags=(),
            prompt_mode="file",
        )

        mock_process = AsyncMock()
        mock_process.terminate = MagicMock()
        mock_process.kill = MagicMock()
        mock_process.wait = AsyncMock(return_value=0)
        mock_process.returncode = 0

        with patch(
            "ralph.adapters.backends.subprocess.asyncio.create_subprocess_exec",
            return_value=mock_process,
        ):
            call_count = 0

            async def mock_wait_for(coro: object, *, timeout: float) -> object:
                nonlocal call_count
                call_count += 1
                if call_count == 1:
                    raise TimeoutError
                return await mock_process.wait()

            with patch(
                "ralph.adapters.backends.subprocess.asyncio.wait_for",
                side_effect=mock_wait_for,
            ):
                output, exit_code = await backend.execute(Path("test.md"), timeout=5)

        mock_process.terminate.assert_called_once()
        mock_process.kill.assert_not_called()
        assert exit_code == -1
        assert "Timeout" in output

    async def test_kill_after_sigterm_timeout(self) -> None:
        """If process doesn't exit after SIGTERM, escalate to SIGKILL."""
        backend = SubprocessBackend(
            name="stub",
            command="stub",
            flags=(),
            prompt_mode="file",
        )

        mock_process = AsyncMock()
        mock_process.terminate = MagicMock()
        mock_process.kill = MagicMock()
        mock_process.wait = AsyncMock(return_value=-9)
        mock_process.returncode = -9

        with patch(
            "ralph.adapters.backends.subprocess.asyncio.create_subprocess_exec",
            return_value=mock_process,
        ):

            async def mock_wait_for(coro: object, *, timeout: float) -> object:
                raise TimeoutError

            with patch(
                "ralph.adapters.backends.subprocess.asyncio.wait_for",
                side_effect=mock_wait_for,
            ):
                output, exit_code = await backend.execute(Path("test.md"), timeout=5)

        mock_process.terminate.assert_called_once()
        mock_process.kill.assert_called_once()
        assert exit_code == -1
