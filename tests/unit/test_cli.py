"""
Tests for CLI interface.
"""

from __future__ import annotations

import subprocess
import sys


class TestCLI:
    def test_cli_help_available(self) -> None:
        result = subprocess.run(
            [sys.executable, "-m", "ralph", "--help"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert result.returncode == 0
        assert "ralph" in result.stdout.lower() or "Ralph" in result.stdout

    def test_cli_version_command(self) -> None:
        result = subprocess.run(
            [sys.executable, "-m", "ralph", "version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert result.returncode == 0

    def test_cli_no_async_mode_flag(self) -> None:
        """The --async-mode flag should no longer exist."""
        result = subprocess.run(
            [sys.executable, "-m", "ralph", "run", "--help"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert "--async-mode" not in result.stdout

    def test_cli_status_command_exists(self) -> None:
        """The status command should be available."""
        result = subprocess.run(
            [sys.executable, "-m", "ralph", "status", "--help"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert result.returncode == 0
        assert "state" in result.stdout.lower() or "status" in result.stdout.lower()

    def test_cli_reset_command_exists(self) -> None:
        """The reset command should be available."""
        result = subprocess.run(
            [sys.executable, "-m", "ralph", "reset", "--help"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert result.returncode == 0
        assert "reset" in result.stdout.lower()
