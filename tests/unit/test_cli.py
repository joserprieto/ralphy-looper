"""
Tests for CLI interface.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from typer.testing import CliRunner

from ralph.adapters.cli.typer_app import app

runner = CliRunner()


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


class TestInitCommand:
    """Tests for the ralph init CLI command."""

    def test_init_creates_directory_structure(self, tmp_path: Path) -> None:
        """ralph init creates prompts/, state/, logs/, output/ directories."""
        project_dir = tmp_path / "new-project"
        result = runner.invoke(app, ["init", str(project_dir)])

        assert result.exit_code == 0
        for dir_name in ["prompts", "state", "logs", "output"]:
            assert (project_dir / dir_name).is_dir(), f"{dir_name}/ not created"

    def test_init_creates_template_files(self, tmp_path: Path) -> None:
        """ralph init creates ralph.yaml and prompts/phase-01-main.md."""
        project_dir = tmp_path / "new-project"
        result = runner.invoke(app, ["init", str(project_dir)])

        assert result.exit_code == 0
        assert (project_dir / "ralph.yaml").is_file()
        assert (project_dir / "prompts" / "phase-01-main.md").is_file()

        # Verify template content is valid
        yaml_content = (project_dir / "ralph.yaml").read_text()
        assert "version:" in yaml_content
        assert "phases:" in yaml_content

    def test_init_force_overwrites(self, tmp_path: Path) -> None:
        """ralph init --force overwrites existing files."""
        project_dir = tmp_path / "existing-project"
        project_dir.mkdir()
        (project_dir / "prompts").mkdir()

        # Create existing file with custom content
        yaml_path = project_dir / "ralph.yaml"
        yaml_path.write_text("custom: content")

        result = runner.invoke(app, ["init", str(project_dir), "--force"])

        assert result.exit_code == 0
        # File should be overwritten with template content
        new_content = yaml_path.read_text()
        assert "custom: content" not in new_content
        assert "version:" in new_content

    def test_init_fails_on_existing_without_force(self, tmp_path: Path) -> None:
        """Without --force, existing files are skipped (not overwritten)."""
        project_dir = tmp_path / "existing-project"
        project_dir.mkdir()

        # Create existing file
        yaml_path = project_dir / "ralph.yaml"
        yaml_path.write_text("custom: content")

        result = runner.invoke(app, ["init", str(project_dir)])

        assert result.exit_code == 0
        # Existing file should NOT be overwritten
        assert yaml_path.read_text() == "custom: content"
        assert "Skipped" in result.output
