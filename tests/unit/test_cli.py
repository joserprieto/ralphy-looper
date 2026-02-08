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
        assert "0.3.0" in result.stdout
