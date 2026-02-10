"""Tests for backend registry (config-based, ADR-018)."""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.adapters.backends import _BACKEND_CONFIGS, REGISTRY, get_backend
from ralph.adapters.backends.subprocess import SubprocessBackend


class TestBackendRegistry:
    def test_backend_configs_contains_all_backends(self) -> None:
        assert "claude" in _BACKEND_CONFIGS
        assert "gemini" in _BACKEND_CONFIGS
        assert "codex" in _BACKEND_CONFIGS

    def test_registry_alias_equals_configs(self) -> None:
        assert REGISTRY is _BACKEND_CONFIGS

    def test_get_backend_claude_returns_subprocess(self) -> None:
        backend = get_backend("claude")
        assert isinstance(backend, SubprocessBackend)
        assert backend.name == "claude"

    def test_get_backend_claude_stream_json_has_processor(self) -> None:
        backend = get_backend("claude", output_format="stream-json")
        assert isinstance(backend, SubprocessBackend)
        assert backend.execution_metadata is None  # processor exists but no data yet
        # Verify processor adds stream-json flags
        cmd = backend.build_command(Path("prompt.md"))
        assert "--output-format" in cmd
        assert "stream-json" in cmd

    def test_get_backend_gemini_no_processor(self) -> None:
        backend = get_backend("gemini")
        assert isinstance(backend, SubprocessBackend)
        assert backend.name == "gemini"
        assert backend.execution_metadata is None

    def test_get_backend_codex_no_processor(self) -> None:
        backend = get_backend("codex")
        assert isinstance(backend, SubprocessBackend)
        assert backend.name == "codex"

    def test_get_backend_unknown_raises(self) -> None:
        with pytest.raises(KeyError, match="Unknown backend"):
            get_backend("unknown")

    def test_get_backend_custom_command(self) -> None:
        backend = get_backend("claude", command="my-claude")
        cmd = backend.build_command(Path("prompt.md"))
        assert cmd[0] == "my-claude"

    def test_get_backend_custom_flags(self) -> None:
        backend = get_backend("claude", flags=("--custom",))
        cmd = backend.build_command(Path("prompt.md"))
        assert "--custom" in cmd
        assert "-p" not in cmd

    def test_claude_default_prompt_mode_is_stdin(self) -> None:
        """Claude uses stdin by default (not file path as argument)."""
        backend = get_backend("claude")
        cmd = backend.build_command(Path("prompt.md"))
        # stdin mode: prompt file NOT appended as positional argument
        assert "prompt.md" not in cmd

    def test_codex_default_prompt_mode_is_file(self) -> None:
        """Codex uses file mode by default (path as argument)."""
        backend = get_backend("codex")
        cmd = backend.build_command(Path("prompt.md"))
        assert "prompt.md" in cmd

    def test_prompt_mode_none_uses_registry_default(self) -> None:
        """When prompt_mode=None, per-backend registry default is used."""
        # Claude registry default is stdin
        backend = get_backend("claude", prompt_mode=None)
        cmd = backend.build_command(Path("prompt.md"))
        assert "prompt.md" not in cmd

    def test_prompt_mode_override(self) -> None:
        """Explicit prompt_mode overrides registry default."""
        # Force Claude to file mode
        backend = get_backend("claude", prompt_mode="file")
        cmd = backend.build_command(Path("prompt.md"))
        assert "prompt.md" in cmd
