"""
Tests for SubprocessBackend streaming callback.

Migrated from BaseBackend streaming tests (ADR-018).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.adapters.backends.subprocess import SubprocessBackend


class TestBaseBackendStreaming:
    @pytest.fixture
    def prompt_file(self, tmp_path: Path) -> Path:
        p = tmp_path / "prompt.md"
        p.write_text("test prompt")
        return p

    async def test_streaming_callback_receives_lines(self, prompt_file: Path) -> None:
        lines: list[str] = []
        backend = SubprocessBackend(
            name="multiline",
            command="python3",
            flags=("-c", 'import sys; [print(f"line {i}") for i in range(5)]'),
            prompt_mode="file",
        )
        output, exit_code = await backend.execute(
            prompt_file, timeout=10, on_output=lambda line: lines.append(line)
        )
        assert exit_code == 0
        assert len(lines) == 5
        assert "line 0" in lines[0]
        assert "line 4" in lines[4]
        # Full output should also be returned
        assert "line 0" in output
        assert "line 4" in output

    async def test_no_callback_still_works(self, prompt_file: Path) -> None:
        backend = SubprocessBackend(
            name="multiline",
            command="python3",
            flags=("-c", 'import sys; [print(f"line {i}") for i in range(5)]'),
            prompt_mode="file",
        )
        output, exit_code = await backend.execute(prompt_file, timeout=10)
        assert exit_code == 0
        assert "line 0" in output
        assert "line 4" in output

    async def test_stderr_included_in_output_not_streamed(self, prompt_file: Path) -> None:
        streamed: list[str] = []
        backend = SubprocessBackend(
            name="stderr-test",
            command="python3",
            flags=(
                "-c",
                "import sys; print('stdout-line'); sys.stderr.write('stderr-line\\n')",
            ),
            prompt_mode="file",
        )
        output, exit_code = await backend.execute(
            prompt_file, timeout=10, on_output=lambda line: streamed.append(line)
        )
        assert exit_code == 0
        # stderr should be in final output
        assert "stderr-line" in output
        # stderr should NOT be in streamed callback
        assert all("stderr-line" not in line for line in streamed)
        # stdout should be in streamed callback
        assert any("stdout-line" in line for line in streamed)

    async def test_streaming_with_timeout(self, prompt_file: Path) -> None:
        lines: list[str] = []
        backend = SubprocessBackend(
            name="timeout",
            command="python3",
            flags=("-c", "import time; print('before'); time.sleep(10); print('after')"),
            prompt_mode="file",
        )
        output, exit_code = await backend.execute(
            prompt_file, timeout=1, on_output=lambda line: lines.append(line)
        )
        assert exit_code == -1
        assert "Timeout" in output

    async def test_output_truncation_with_streaming(self, prompt_file: Path) -> None:
        import ralph.adapters.backends.subprocess as sub_module

        original_max = sub_module.MAX_OUTPUT_BYTES
        sub_module.MAX_OUTPUT_BYTES = 50

        try:
            lines: list[str] = []
            backend = SubprocessBackend(
                name="truncate",
                command="python3",
                flags=("-c", "print('x' * 200)"),
                prompt_mode="file",
            )
            output, exit_code = await backend.execute(
                prompt_file, timeout=10, on_output=lambda line: lines.append(line)
            )
            assert exit_code == 0
            assert "[Ralph] Output truncated" in output
            assert len(output) <= 50 + 50  # slack for truncation msg
        finally:
            sub_module.MAX_OUTPUT_BYTES = original_max

    async def test_callback_exception_does_not_crash(self, prompt_file: Path) -> None:
        """Callback that raises should not crash execution."""

        def bad_callback(line: str) -> None:
            raise ValueError("oops")

        backend = SubprocessBackend(
            name="multiline",
            command="python3",
            flags=("-c", 'import sys; [print(f"line {i}") for i in range(5)]'),
            prompt_mode="file",
        )
        output, exit_code = await backend.execute(prompt_file, timeout=10, on_output=bad_callback)
        assert exit_code == 0
        assert "line 0" in output
