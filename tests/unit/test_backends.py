"""
Tests for backend implementations and registry.

Tests build_command, configuration, and registry lookup.
Execution tests are in tests/unit/test_base_backend.py.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.adapters.backends.claude import ClaudeBackend
from ralph.adapters.backends.codex import CodexBackend
from ralph.adapters.backends.gemini import GeminiBackend


class TestClaudeBackend:
    def test_claude_name(self) -> None:
        backend = ClaudeBackend()
        assert backend.name == "claude"

    def test_claude_default_flags_in_command(self, tmp_path: Path) -> None:
        backend = ClaudeBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("test")
        cmd = backend.build_command(prompt)
        assert "-p" in cmd
        assert "--dangerously-skip-permissions" in cmd

    def test_claude_file_mode(self, tmp_path: Path) -> None:
        backend = ClaudeBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("test")
        cmd = backend.build_command(prompt)
        assert str(prompt) in cmd

    def test_claude_custom_flags(self, tmp_path: Path) -> None:
        backend = ClaudeBackend(flags=("--custom", "--flags"))
        prompt = tmp_path / "prompt.md"
        prompt.write_text("test")
        cmd = backend.build_command(prompt)
        assert "--custom" in cmd
        assert "--flags" in cmd
        assert "-p" not in cmd


class TestGeminiBackend:
    def test_gemini_name(self) -> None:
        backend = GeminiBackend()
        assert backend.name == "gemini"

    def test_gemini_stdin_mode(self, tmp_path: Path) -> None:
        backend = GeminiBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("test")
        cmd = backend.build_command(prompt)
        assert str(prompt) not in cmd


class TestCodexBackend:
    def test_codex_name(self) -> None:
        backend = CodexBackend()
        assert backend.name == "codex"

    def test_codex_full_auto_flag(self, tmp_path: Path) -> None:
        backend = CodexBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("test")
        cmd = backend.build_command(prompt)
        assert "--full-auto" in cmd

    def test_codex_file_mode(self, tmp_path: Path) -> None:
        backend = CodexBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("test")
        cmd = backend.build_command(prompt)
        assert str(prompt) in cmd


class TestBackendRegistry:
    def test_backend_registry_all(self) -> None:
        from ralph.adapters.backends import get_backend

        for name in ("claude", "gemini", "codex"):
            backend = get_backend(name)
            assert backend.name == name

    def test_backend_registry_unknown(self) -> None:
        from ralph.adapters.backends import get_backend

        with pytest.raises(KeyError, match="Unknown backend"):
            get_backend("unknown")

    def test_custom_command(self) -> None:
        from ralph.adapters.backends import get_backend

        backend = get_backend("claude", command="my-claude")
        cmd = backend.build_command(Path("prompt.md"))
        assert cmd[0] == "my-claude"

    def test_custom_flags(self) -> None:
        from ralph.adapters.backends import get_backend

        backend = get_backend("claude", flags=("--custom",))
        cmd = backend.build_command(Path("prompt.md"))
        assert "--custom" in cmd
        assert "-p" not in cmd


class TestBackendPortIsAsync:
    """Verify that BackendPort.execute is async."""

    def test_backend_port_has_async_execute(self) -> None:
        import asyncio

        from ralph.ports.backend import BackendPort

        assert hasattr(BackendPort, "execute")
        assert asyncio.iscoroutinefunction(BackendPort.execute)

    def test_base_backend_has_async_execute(self) -> None:
        import asyncio

        from ralph.adapters.backends.base import BaseBackend

        assert asyncio.iscoroutinefunction(BaseBackend.execute)
