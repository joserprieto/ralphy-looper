"""
Tests for BaseBackend execution.

Tests async execute, timeout, not-found, stdin mode, and cancellation.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.adapters.backends.base import BaseBackend


class ConcreteBackend(BaseBackend):
    """Concrete implementation for testing."""

    _name = "test"
    _default_command = "echo"
    _default_flags = ("-n", "hello")
    _default_prompt_mode = "file"


class StdinBackend(BaseBackend):
    """Stdin-mode backend for testing."""

    _name = "test-stdin"
    _default_command = "cat"
    _default_flags = ()
    _default_prompt_mode = "stdin"


class TestBaseBackend:
    @pytest.fixture
    def prompt_file(self, tmp_path: Path) -> Path:
        p = tmp_path / "prompt.md"
        p.write_text("test prompt content")
        return p

    async def test_execute_echo_command(self, prompt_file: Path) -> None:
        backend = ConcreteBackend()
        output, exit_code = await backend.execute(prompt_file, timeout=10)
        assert exit_code == 0
        assert "hello" in output

    async def test_execute_timeout(self, prompt_file: Path) -> None:
        backend = StdinBackend(command="sleep", flags=("10",))
        output, exit_code = await backend.execute(prompt_file, timeout=1)
        assert exit_code == -1
        assert "Timeout" in output

    async def test_execute_command_not_found(self, prompt_file: Path) -> None:
        backend = ConcreteBackend(command="nonexistent_command_xyz_12345", flags=())
        output, exit_code = await backend.execute(prompt_file, timeout=10)
        assert exit_code == -2
        assert "not found" in output.lower() or "Backend not found" in output

    async def test_execute_stdin_mode(self, prompt_file: Path) -> None:
        backend = StdinBackend(command="wc", flags=("-c",))
        output, exit_code = await backend.execute(prompt_file, timeout=10)
        assert exit_code == 0
        assert "19" in output.strip()

    def test_build_command_file_mode(self, prompt_file: Path) -> None:
        backend = ConcreteBackend()
        cmd = backend.build_command(prompt_file)
        assert cmd == ["echo", "-n", "hello", str(prompt_file)]

    def test_build_command_stdin_mode(self, prompt_file: Path) -> None:
        backend = StdinBackend()
        cmd = backend.build_command(prompt_file)
        assert str(prompt_file) not in cmd
        assert cmd == ["cat"]

    async def test_output_truncated_at_max_size(self, prompt_file: Path) -> None:
        """Output exceeding MAX_OUTPUT_BYTES should be truncated."""
        from ralph.adapters.backends.base import MAX_OUTPUT_BYTES

        # Generate output larger than the limit by echoing a large payload
        payload_size = 1024  # Use small limit for testing
        original_max = MAX_OUTPUT_BYTES

        # Monkey-patch the limit to a small value for testing
        import ralph.adapters.backends.base as base_module

        base_module.MAX_OUTPUT_BYTES = 100

        try:
            # Use python to generate large output
            backend = ConcreteBackend(
                command="python3",
                flags=("-c", f"print('x' * {payload_size})"),
            )
            output, exit_code = await backend.execute(prompt_file, timeout=10)
            assert exit_code == 0
            assert len(output) <= 100 + 50  # Allow some slack for truncation message
        finally:
            base_module.MAX_OUTPUT_BYTES = original_max

    async def test_cancelled_error_handled(self, prompt_file: Path) -> None:
        """CancelledError during execution returns (-3) without leaving orphan."""
        import asyncio

        backend = StdinBackend(command="sleep", flags=("30",))
        task: asyncio.Task[tuple[str, int]] = asyncio.create_task(
            backend.execute(prompt_file, timeout=60)
        )
        await asyncio.sleep(0.2)
        task.cancel()
        output, exit_code = await task
        assert exit_code == -3
        assert "Cancelled" in output
