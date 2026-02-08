"""
Tests for async backend implementations and registry.

TDD: These tests were written BEFORE the implementation.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.adapters.backends.async_claude import AsyncClaudeBackend
from ralph.adapters.backends.async_codex import AsyncCodexBackend
from ralph.adapters.backends.async_gemini import AsyncGeminiBackend


class TestAsyncClaudeBackend:
    def test_async_claude_name(self) -> None:
        backend = AsyncClaudeBackend()
        assert backend.name == "claude"

    def test_async_claude_default_flags_in_command(self, tmp_path: Path) -> None:
        backend = AsyncClaudeBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("test")
        cmd = backend.build_command(prompt)
        assert "-p" in cmd
        assert "--dangerously-skip-permissions" in cmd

    def test_async_claude_file_mode(self, tmp_path: Path) -> None:
        backend = AsyncClaudeBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("test")
        cmd = backend.build_command(prompt)
        assert str(prompt) in cmd  # file mode includes prompt path


class TestAsyncGeminiBackend:
    def test_async_gemini_name(self) -> None:
        backend = AsyncGeminiBackend()
        assert backend.name == "gemini"

    def test_async_gemini_stdin_mode(self, tmp_path: Path) -> None:
        backend = AsyncGeminiBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("test")
        cmd = backend.build_command(prompt)
        assert str(prompt) not in cmd  # stdin mode excludes prompt path


class TestAsyncCodexBackend:
    def test_async_codex_name(self) -> None:
        backend = AsyncCodexBackend()
        assert backend.name == "codex"

    def test_async_codex_full_auto_flag(self, tmp_path: Path) -> None:
        backend = AsyncCodexBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("test")
        cmd = backend.build_command(prompt)
        assert "--full-auto" in cmd


class TestAsyncBackendRegistry:
    def test_async_backend_registry_all(self) -> None:
        from ralph.adapters.backends import get_async_backend

        for name in ("claude", "gemini", "codex"):
            backend = get_async_backend(name)
            assert backend.name == name

    def test_async_backend_registry_unknown(self) -> None:
        from ralph.adapters.backends import get_async_backend

        with pytest.raises(KeyError, match="Unknown async backend"):
            get_async_backend("unknown")
