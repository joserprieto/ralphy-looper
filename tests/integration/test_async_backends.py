"""
Integration tests for async backends.

Use real commands (echo, sleep, wc) — no external LLM deps.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.adapters.backends.async_base import AsyncBaseBackend


class EchoAsyncBackend(AsyncBaseBackend):
    """Async backend using echo for testing."""

    _name = "echo"
    _default_command = "echo"
    _default_flags = ("-n", "hello async")
    _default_prompt_mode = "file"


class StdinAsyncBackend(AsyncBaseBackend):
    """Async backend using stdin mode for testing."""

    _name = "stdin-test"
    _default_command = "wc"
    _default_flags = ("-c",)
    _default_prompt_mode = "stdin"


class TestAsyncBackendIntegration:
    @pytest.fixture
    def prompt_file(self, tmp_path: Path) -> Path:
        p = tmp_path / "prompt.md"
        p.write_text("async integration test content")
        return p

    async def test_async_echo_execution(self, prompt_file: Path) -> None:
        backend = EchoAsyncBackend()
        output, exit_code = await backend.execute(prompt_file, timeout=10)
        assert exit_code == 0
        assert "hello async" in output

    async def test_async_timeout_handling(self, prompt_file: Path) -> None:
        backend = StdinAsyncBackend(command="sleep", flags=("10",))
        output, exit_code = await backend.execute(prompt_file, timeout=1)
        assert exit_code == -1
        assert "Timeout" in output

    async def test_async_command_not_found(self, prompt_file: Path) -> None:
        backend = EchoAsyncBackend(command="nonexistent_cmd_xyz_99999", flags=())
        output, exit_code = await backend.execute(prompt_file, timeout=10)
        assert exit_code == -2

    async def test_async_stdin_execution(self, prompt_file: Path) -> None:
        backend = StdinAsyncBackend()
        output, exit_code = await backend.execute(prompt_file, timeout=10)
        assert exit_code == 0
        # "async integration test content" = 30 bytes
        assert "30" in output.strip()
