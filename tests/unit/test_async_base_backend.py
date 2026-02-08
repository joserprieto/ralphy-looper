"""
Tests for AsyncBaseBackend.

TDD: These tests were written BEFORE the implementation.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.adapters.backends.async_base import AsyncBaseBackend


class ConcreteAsyncBackend(AsyncBaseBackend):
    """Concrete implementation for testing."""

    _name = "test-async"
    _default_command = "echo"
    _default_flags = ("-n", "hello")
    _default_prompt_mode = "file"


class StdinAsyncBackend(AsyncBaseBackend):
    """Stdin-mode backend for testing."""

    _name = "test-stdin"
    _default_command = "cat"
    _default_flags = ()
    _default_prompt_mode = "stdin"


class TestAsyncBaseBackend:
    @pytest.fixture
    def prompt_file(self, tmp_path: Path) -> Path:
        p = tmp_path / "prompt.md"
        p.write_text("test prompt content")
        return p

    async def test_execute_echo_command(self, prompt_file: Path) -> None:
        backend = ConcreteAsyncBackend()
        output, exit_code = await backend.execute(prompt_file, timeout=10)
        assert exit_code == 0
        assert "hello" in output

    async def test_execute_timeout(self, prompt_file: Path) -> None:
        # Use stdin mode so prompt_file isn't passed as arg to sleep
        backend = StdinAsyncBackend(command="sleep", flags=("10",))
        output, exit_code = await backend.execute(prompt_file, timeout=1)
        assert exit_code == -1
        assert "Timeout" in output

    async def test_execute_command_not_found(self, prompt_file: Path) -> None:
        backend = ConcreteAsyncBackend(command="nonexistent_command_xyz_12345", flags=())
        output, exit_code = await backend.execute(prompt_file, timeout=10)
        assert exit_code == -2
        assert "not found" in output.lower() or "Backend not found" in output

    async def test_execute_stdin_mode(self, prompt_file: Path) -> None:
        backend = StdinAsyncBackend(command="wc", flags=("-c",))
        output, exit_code = await backend.execute(prompt_file, timeout=10)
        assert exit_code == 0
        # wc -c counts bytes: "test prompt content" = 19 bytes
        assert "19" in output.strip()

    def test_build_command_file_mode(self, prompt_file: Path) -> None:
        backend = ConcreteAsyncBackend()
        cmd = backend.build_command(prompt_file)
        assert cmd == ["echo", "-n", "hello", str(prompt_file)]

    def test_build_command_stdin_mode(self, prompt_file: Path) -> None:
        backend = StdinAsyncBackend()
        cmd = backend.build_command(prompt_file)
        # stdin mode: prompt file should NOT be in command
        assert str(prompt_file) not in cmd
        assert cmd == ["cat"]

    async def test_cancelled_error_handled(self, prompt_file: Path) -> None:
        """CancelledError during execution returns (-3) without leaving orphan."""
        import asyncio

        backend = StdinAsyncBackend(command="sleep", flags=("30",))
        task = asyncio.create_task(backend.execute(prompt_file, timeout=60))
        await asyncio.sleep(0.2)  # Let process start
        task.cancel()
        output, exit_code = await task
        assert exit_code == -3
        assert "Cancelled" in output
