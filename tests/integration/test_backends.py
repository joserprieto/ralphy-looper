"""
Integration tests for backend adapters.

Use real commands (echo, sleep, wc) — no external LLM deps.
All backends are async-native.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.adapters.backends import get_backend
from ralph.adapters.backends.base import BaseBackend
from ralph.adapters.backends.claude import ClaudeBackend
from ralph.adapters.backends.codex import CodexBackend
from ralph.adapters.backends.gemini import GeminiBackend


class EchoBackend(BaseBackend):
    """Backend using echo for testing."""

    _name = "echo"
    _default_command = "echo"
    _default_flags = ("-n", "hello")
    _default_prompt_mode = "file"


class StdinBackend(BaseBackend):
    """Backend using stdin mode for testing."""

    _name = "stdin-test"
    _default_command = "wc"
    _default_flags = ("-c",)
    _default_prompt_mode = "stdin"


class TestClaudeBackend:
    """Tests for ClaudeBackend."""

    def test_default_name(self) -> None:
        backend = ClaudeBackend()
        assert backend.name == "claude"

    def test_build_command_default(self, tmp_path: Path) -> None:
        backend = ClaudeBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        cmd = backend.build_command(prompt)
        assert cmd[0] == "claude"
        assert "-p" in cmd
        assert "--dangerously-skip-permissions" in cmd
        assert str(prompt) in cmd

    def test_build_command_custom_flags(self, tmp_path: Path) -> None:
        backend = ClaudeBackend(flags=("--custom", "--flags"))
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        cmd = backend.build_command(prompt)
        assert "--custom" in cmd
        assert "--flags" in cmd
        assert "-p" not in cmd

    async def test_execute_with_echo(self, tmp_path: Path) -> None:
        backend = ClaudeBackend(command="echo", flags=("-n", "Hello"))
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        output, exit_code = await backend.execute(prompt, timeout=10)
        assert exit_code == 0
        assert "Hello" in output


class TestGeminiBackend:
    """Tests for GeminiBackend."""

    def test_default_name(self) -> None:
        backend = GeminiBackend()
        assert backend.name == "gemini"

    def test_stdin_mode(self, tmp_path: Path) -> None:
        backend = GeminiBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        cmd = backend.build_command(prompt)
        assert str(prompt) not in cmd

    async def test_execute_stdin_with_wc(self, tmp_path: Path) -> None:
        backend = GeminiBackend(command="wc", flags=("-c",))
        prompt = tmp_path / "prompt.md"
        prompt.write_text("Test content")
        output, exit_code = await backend.execute(prompt, timeout=10)
        assert exit_code == 0
        assert "12" in output


class TestCodexBackend:
    """Tests for CodexBackend."""

    def test_default_name(self) -> None:
        backend = CodexBackend()
        assert backend.name == "codex"

    def test_file_mode_by_default(self, tmp_path: Path) -> None:
        backend = CodexBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        cmd = backend.build_command(prompt)
        assert str(prompt) in cmd

    def test_default_flags(self, tmp_path: Path) -> None:
        backend = CodexBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        cmd = backend.build_command(prompt)
        assert "--full-auto" in cmd

    async def test_execute_with_echo(self, tmp_path: Path) -> None:
        backend = CodexBackend(command="echo", flags=("-n", "Codex"))
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        output, exit_code = await backend.execute(prompt, timeout=10)
        assert exit_code == 0
        assert "Codex" in output


class TestBackendRegistry:
    """Tests for backend registry."""

    def test_get_claude(self) -> None:
        backend = get_backend("claude")
        assert backend.name == "claude"

    def test_get_gemini(self) -> None:
        backend = get_backend("gemini")
        assert backend.name == "gemini"

    def test_get_codex(self) -> None:
        backend = get_backend("codex")
        assert backend.name == "codex"

    def test_unknown_backend(self) -> None:
        with pytest.raises(KeyError, match="Unknown backend"):
            get_backend("unknown")

    def test_custom_command(self) -> None:
        backend = get_backend("claude", command="my-claude")
        cmd = backend.build_command(Path("prompt.md"))
        assert cmd[0] == "my-claude"

    def test_custom_flags(self) -> None:
        backend = get_backend("claude", flags=("--custom",))
        cmd = backend.build_command(Path("prompt.md"))
        assert "--custom" in cmd
        assert "-p" not in cmd


class TestBackendExecution:
    """Tests for actual command execution."""

    async def test_echo_execution(self, tmp_path: Path) -> None:
        backend = EchoBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("test")
        output, exit_code = await backend.execute(prompt, timeout=10)
        assert exit_code == 0
        assert "hello" in output

    async def test_timeout_handling(self, tmp_path: Path) -> None:
        backend = StdinBackend(command="sleep", flags=("10",))
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        output, exit_code = await backend.execute(prompt, timeout=1)
        assert exit_code == -1
        assert "Timeout" in output

    async def test_command_not_found(self, tmp_path: Path) -> None:
        backend = EchoBackend(command="nonexistent_command_12345", flags=())
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")
        output, exit_code = await backend.execute(prompt, timeout=10)
        assert exit_code == -2
        assert "not found" in output

    async def test_stdin_execution(self, tmp_path: Path) -> None:
        backend = StdinBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("async integration test content")
        output, exit_code = await backend.execute(prompt, timeout=10)
        assert exit_code == 0
        assert "30" in output.strip()
