"""Tests for SubprocessBackend (ADR-018 — composition over inheritance)."""

from __future__ import annotations

import asyncio
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from ralph.adapters.backends.claude_stream import ClaudeStreamProcessor
from ralph.adapters.backends.subprocess import SubprocessBackend
from ralph.ports.execution import ExecutionMetadata


class TestSubprocessBackendUnit:
    @pytest.fixture
    def prompt_file(self, tmp_path: Path) -> Path:
        p = tmp_path / "prompt.md"
        p.write_text("test prompt content")
        return p

    def test_name_property(self) -> None:
        backend = SubprocessBackend(
            name="test",
            command="echo",
            flags=("-n", "hi"),
            prompt_mode="file",
        )
        assert backend.name == "test"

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
        assert cmd == ["cat"]
        assert str(prompt_file) not in cmd

    def test_build_command_with_processor_inserts_extra_flags(self, prompt_file: Path) -> None:
        proc = ClaudeStreamProcessor()
        backend = SubprocessBackend(
            name="claude",
            command="claude",
            flags=("-p", "--dangerously-skip-permissions"),
            prompt_mode="file",
            line_processor=proc,
        )
        cmd = backend.build_command(prompt_file)
        # Extra flags before prompt file
        assert "--output-format" in cmd
        assert "stream-json" in cmd
        assert "--verbose" in cmd
        # Original flags still present
        assert "-p" in cmd
        assert "--dangerously-skip-permissions" in cmd
        # Prompt file is last
        assert cmd[-1] == str(prompt_file)

    def test_build_command_with_processor_stdin_mode(self, prompt_file: Path) -> None:
        proc = ClaudeStreamProcessor()
        backend = SubprocessBackend(
            name="claude",
            command="claude",
            flags=("-p",),
            prompt_mode="stdin",
            line_processor=proc,
        )
        cmd = backend.build_command(prompt_file)
        assert "--output-format" in cmd
        assert str(prompt_file) not in cmd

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
            command="nonexistent_cmd_xyz_12345",
            flags=(),
            prompt_mode="file",
        )
        output, exit_code = await backend.execute(prompt_file, timeout=10)
        assert exit_code == -2
        assert "not found" in output.lower() or "Backend not found" in output

    async def test_execute_cancelled(self, prompt_file: Path) -> None:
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

    async def test_execute_output_truncated(self, prompt_file: Path) -> None:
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
            assert "[Ralph] Output truncated" in output
            assert len(output) <= 100 + 50
        finally:
            sub_module.MAX_OUTPUT_BYTES = original_max

    async def test_execute_on_output_callback(self, prompt_file: Path) -> None:
        lines: list[str] = []
        backend = SubprocessBackend(
            name="test",
            command="python3",
            flags=("-c", 'import sys; [print(f"line {i}") for i in range(5)]'),
            prompt_mode="file",
        )
        output, exit_code = await backend.execute(
            prompt_file,
            timeout=10,
            on_output=lambda line: lines.append(line),
        )
        assert exit_code == 0
        assert len(lines) == 5
        assert "line 0" in lines[0]

    async def test_callback_exception_does_not_crash(self, prompt_file: Path) -> None:
        def bad_callback(line: str) -> None:
            raise ValueError("oops")

        backend = SubprocessBackend(
            name="test",
            command="python3",
            flags=("-c", 'import sys; [print(f"line {i}") for i in range(3)]'),
            prompt_mode="file",
        )
        output, exit_code = await backend.execute(
            prompt_file,
            timeout=10,
            on_output=bad_callback,
        )
        assert exit_code == 0
        assert "line 0" in output

    async def test_execute_without_processor_returns_raw_lines(self, prompt_file: Path) -> None:
        backend = SubprocessBackend(
            name="test",
            command="echo",
            flags=("raw text",),
            prompt_mode="file",
        )
        output, exit_code = await backend.execute(prompt_file, timeout=10)
        assert exit_code == 0
        assert "raw text" in output

    async def test_execute_with_processor_delegates(self, prompt_file: Path) -> None:
        proc = MagicMock(spec=ClaudeStreamProcessor)
        proc.process_line.return_value = "TRANSFORMED"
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
        assert "TRANSFORMED" in output
        proc.reset.assert_called_once()
        assert proc.process_line.called

    def test_execution_metadata_none_without_processor(self) -> None:
        backend = SubprocessBackend(
            name="test",
            command="echo",
            flags=(),
            prompt_mode="file",
        )
        assert backend.execution_metadata is None

    def test_execution_metadata_delegates_to_processor(self) -> None:
        proc = MagicMock(spec=ClaudeStreamProcessor)
        mock_meta = ExecutionMetadata(model="test-model")
        proc.execution_metadata = mock_meta
        backend = SubprocessBackend(
            name="test",
            command="echo",
            flags=(),
            prompt_mode="file",
            line_processor=proc,
        )
        assert backend.execution_metadata is mock_meta
