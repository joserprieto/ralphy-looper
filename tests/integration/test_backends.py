"""
Integration tests for backend adapters.

Tests backend command building and execution with real subprocess calls.
Uses 'echo' as a safe backend for testing.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.adapters.backends import ClaudeBackend, CodexBackend, GeminiBackend, get_backend


class TestClaudeBackend:
    """Tests for ClaudeBackend."""

    def test_default_name(self) -> None:
        """Backend has correct name."""
        backend = ClaudeBackend()
        assert backend.name == "claude"

    def test_build_command_default(self, tmp_path: Path) -> None:
        """Build command with default flags."""
        backend = ClaudeBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")

        cmd = backend.build_command(prompt)

        assert cmd[0] == "claude"
        assert "-p" in cmd
        assert "--dangerously-skip-permissions" in cmd
        assert str(prompt) in cmd

    def test_build_command_custom_flags(self, tmp_path: Path) -> None:
        """Build command with custom flags."""
        backend = ClaudeBackend(flags=("--custom", "--flags"))
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")

        cmd = backend.build_command(prompt)

        assert "--custom" in cmd
        assert "--flags" in cmd
        assert "-p" not in cmd  # Default flags replaced

    def test_execute_with_echo(self, tmp_path: Path) -> None:
        """Execute using echo command."""
        backend = ClaudeBackend(command="echo", flags=("-n", "Hello"))
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")

        output, exit_code = backend.execute(prompt, timeout=10)

        assert exit_code == 0
        assert "Hello" in output


class TestGeminiBackend:
    """Tests for GeminiBackend."""

    def test_default_name(self) -> None:
        """Backend has correct name."""
        backend = GeminiBackend()
        assert backend.name == "gemini"

    def test_stdin_mode(self, tmp_path: Path) -> None:
        """Gemini uses stdin mode by default."""
        backend = GeminiBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")

        cmd = backend.build_command(prompt)

        # In stdin mode, prompt file is not in command
        assert str(prompt) not in cmd

    def test_execute_stdin_with_cat(self, tmp_path: Path) -> None:
        """Execute stdin mode - verify stdin is passed."""
        # Use a simple command that accepts stdin
        # In stdin mode, the prompt content is piped to the command
        backend = GeminiBackend(command="wc", flags=("-c",))
        prompt = tmp_path / "prompt.md"
        prompt.write_text("Test content")  # 12 characters

        output, exit_code = backend.execute(prompt, timeout=10)

        assert exit_code == 0
        # wc -c outputs character count
        assert "12" in output


class TestCodexBackend:
    """Tests for CodexBackend."""

    def test_default_name(self) -> None:
        """Backend has correct name."""
        backend = CodexBackend()
        assert backend.name == "codex"

    def test_file_mode_by_default(self, tmp_path: Path) -> None:
        """Codex uses file mode by default."""
        backend = CodexBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")

        cmd = backend.build_command(prompt)

        # In file mode, prompt file is in command
        assert str(prompt) in cmd

    def test_default_flags(self, tmp_path: Path) -> None:
        """Codex has --full-auto flag by default."""
        backend = CodexBackend()
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")

        cmd = backend.build_command(prompt)

        assert "--full-auto" in cmd

    def test_execute_with_echo(self, tmp_path: Path) -> None:
        """Execute using echo command."""
        backend = CodexBackend(command="echo", flags=("-n", "Codex"))
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")

        output, exit_code = backend.execute(prompt, timeout=10)

        assert exit_code == 0
        assert "Codex" in output


class TestBackendRegistry:
    """Tests for backend registry."""

    def test_get_claude(self) -> None:
        """Get Claude backend from registry."""
        backend = get_backend("claude")
        assert backend.name == "claude"

    def test_get_gemini(self) -> None:
        """Get Gemini backend from registry."""
        backend = get_backend("gemini")
        assert backend.name == "gemini"

    def test_get_codex(self) -> None:
        """Get Codex backend from registry."""
        backend = get_backend("codex")
        assert backend.name == "codex"

    def test_unknown_backend(self) -> None:
        """Raise KeyError for unknown backend."""
        with pytest.raises(KeyError, match="Unknown backend"):
            get_backend("unknown")

    def test_custom_command(self) -> None:
        """Override command via factory."""
        backend = get_backend("claude", command="my-claude")
        cmd = backend.build_command(Path("prompt.md"))
        assert cmd[0] == "my-claude"

    def test_custom_flags(self) -> None:
        """Override flags via factory."""
        backend = get_backend("claude", flags=("--custom",))
        cmd = backend.build_command(Path("prompt.md"))
        assert "--custom" in cmd
        assert "-p" not in cmd  # Defaults replaced


class TestBackendExecution:
    """Tests for actual command execution."""

    def test_timeout_handling(self, tmp_path: Path) -> None:
        """Handle command timeout gracefully."""
        # Use bash -c to create a sleep that ignores extra arguments
        backend = ClaudeBackend(command="bash", flags=("-c", "sleep 10"))
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")

        output, exit_code = backend.execute(prompt, timeout=1)

        assert exit_code == -1
        assert "Timeout" in output

    def test_command_not_found(self, tmp_path: Path) -> None:
        """Handle missing command gracefully."""
        backend = ClaudeBackend(command="nonexistent_command_12345")
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Test")

        output, exit_code = backend.execute(prompt, timeout=10)

        assert exit_code == -2
        assert "not found" in output
