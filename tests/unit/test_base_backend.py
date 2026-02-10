"""
Tests for SubprocessBackend execution.

Tests async execute, timeout, not-found, stdin mode, and cancellation.
Migrated from BaseBackend tests (ADR-018).
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from ralph.adapters.backends.claude_stream import ClaudeStreamProcessor
from ralph.adapters.backends.subprocess import SubprocessBackend


class TestBaseBackend:
    @pytest.fixture
    def prompt_file(self, tmp_path: Path) -> Path:
        p = tmp_path / "prompt.md"
        p.write_text("test prompt content")
        return p

    async def test_execute_echo_command(self, prompt_file: Path) -> None:
        backend = SubprocessBackend(
            name="test",
            command="echo",
            flags=("-n", "hello"),
            prompt_mode="file",
        )
        output, exit_code = await backend.execute(prompt_file, timeout=10)
        assert exit_code == 0
        assert "hello" in output

    async def test_execute_timeout(self, prompt_file: Path) -> None:
        backend = SubprocessBackend(
            name="test",
            command="sleep",
            flags=("10",),
            prompt_mode="stdin",
        )
        output, exit_code = await backend.execute(prompt_file, timeout=1)
        assert exit_code == -1
        assert "Timeout" in output

    async def test_execute_command_not_found(self, prompt_file: Path) -> None:
        backend = SubprocessBackend(
            name="test",
            command="nonexistent_command_xyz_12345",
            flags=(),
            prompt_mode="file",
        )
        output, exit_code = await backend.execute(prompt_file, timeout=10)
        assert exit_code == -2
        assert "not found" in output.lower() or "Backend not found" in output

    async def test_execute_stdin_mode(self, prompt_file: Path) -> None:
        backend = SubprocessBackend(
            name="test",
            command="wc",
            flags=("-c",),
            prompt_mode="stdin",
        )
        output, exit_code = await backend.execute(prompt_file, timeout=10)
        assert exit_code == 0
        assert "19" in output.strip()

    def test_build_command_file_mode(self, prompt_file: Path) -> None:
        backend = SubprocessBackend(
            name="test",
            command="echo",
            flags=("-n", "hello"),
            prompt_mode="file",
        )
        cmd = backend.build_command(prompt_file)
        assert cmd == ["echo", "-n", "hello", str(prompt_file)]

    def test_build_command_stdin_mode(self, prompt_file: Path) -> None:
        backend = SubprocessBackend(
            name="test",
            command="cat",
            flags=(),
            prompt_mode="stdin",
        )
        cmd = backend.build_command(prompt_file)
        assert str(prompt_file) not in cmd
        assert cmd == ["cat"]

    async def test_output_truncated_at_max_size(self, prompt_file: Path) -> None:
        """Output exceeding MAX_OUTPUT_BYTES should be truncated."""
        import ralph.adapters.backends.subprocess as sub_module

        original_max = sub_module.MAX_OUTPUT_BYTES
        sub_module.MAX_OUTPUT_BYTES = 100

        try:
            backend = SubprocessBackend(
                name="test",
                command="python3",
                flags=("-c", "print('x' * 1024)"),
                prompt_mode="file",
            )
            output, exit_code = await backend.execute(prompt_file, timeout=10)
            assert exit_code == 0
            assert len(output) <= 100 + 50  # Allow some slack for truncation message
        finally:
            sub_module.MAX_OUTPUT_BYTES = original_max

    async def test_cancelled_error_handled(self, prompt_file: Path) -> None:
        """CancelledError during execution returns (-3) without leaving orphan."""
        import asyncio

        backend = SubprocessBackend(
            name="test",
            command="sleep",
            flags=("30",),
            prompt_mode="stdin",
        )
        task: asyncio.Task[tuple[str, int]] = asyncio.create_task(
            backend.execute(prompt_file, timeout=60)
        )
        await asyncio.sleep(0.2)
        task.cancel()
        output, exit_code = await task
        assert exit_code == -3
        assert "Cancelled" in output

    def test_process_output_line_default_identity(self) -> None:
        """Without processor, lines are returned as-is (identity)."""
        backend = SubprocessBackend(
            name="test",
            command="echo",
            flags=(),
            prompt_mode="file",
        )
        # No processor = identity transform (tested via execute)
        assert backend.execution_metadata is None

    async def test_custom_hook_transforms_output(self, prompt_file: Path) -> None:
        """Processor mock can transform output."""
        proc = MagicMock(spec=ClaudeStreamProcessor)
        proc.process_line.return_value = "UPPER_HELLO\n"
        proc.extra_flags.return_value = ()

        backend = SubprocessBackend(
            name="test",
            command="echo",
            flags=("hello",),
            prompt_mode="file",
            line_processor=proc,
        )
        output, exit_code = await backend.execute(prompt_file, timeout=10)
        assert exit_code == 0
        assert "UPPER_HELLO" in output
