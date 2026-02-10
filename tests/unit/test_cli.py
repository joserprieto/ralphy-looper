"""
Tests for CLI interface.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

from typer.testing import CliRunner

from ralph.adapters.cli.typer_app import app

runner = CliRunner()


def _strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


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


class TestDangerousFlagsWarning:
    """Tests for dangerous flags warning in CLI."""

    def test_warning_on_dangerous_flags(self, tmp_path: Path) -> None:
        """CLI should warn when running with permissive flags."""
        from unittest.mock import patch

        from ralph.adapters.cli.typer_app import _run_orchestrator
        from ralph.ports.config import OrchestratorConfig, PhaseConfig

        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("# Test")

        config = OrchestratorConfig(
            phases=(PhaseConfig(id="test", prompt=prompt_file, name="Test", max_iterations=1),),
            backend_name="claude",
            backend_command="echo",
            backend_flags=("-p", "--dangerously-skip-permissions"),
            max_iterations=1,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
            output_dir=tmp_path / "output",
        )

        printed: list[str] = []

        with (
            patch.object(
                __import__("ralph.adapters.cli.typer_app", fromlist=["console"]).console,
                "print",
                side_effect=lambda msg, **_kw: printed.append(str(msg)),
            ),
            patch(
                "ralph.adapters.cli.typer_app.asyncio.run",
                return_value=0,
            ),
        ):
            _run_orchestrator(config)

        warning_found = any("dangerously-skip-permissions" in msg for msg in printed)
        assert warning_found, f"Expected dangerous flag warning, got: {printed}"

    def test_no_warning_without_dangerous_flags(self, tmp_path: Path) -> None:
        """CLI should NOT warn when no dangerous flags are used."""
        from unittest.mock import patch

        from ralph.adapters.cli.typer_app import _run_orchestrator
        from ralph.ports.config import OrchestratorConfig, PhaseConfig

        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("# Test")

        config = OrchestratorConfig(
            phases=(PhaseConfig(id="test", prompt=prompt_file, name="Test", max_iterations=1),),
            backend_name="claude",
            backend_command="echo",
            backend_flags=("-p",),
            max_iterations=1,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
            output_dir=tmp_path / "output",
        )

        printed: list[str] = []

        with (
            patch.object(
                __import__("ralph.adapters.cli.typer_app", fromlist=["console"]).console,
                "print",
                side_effect=lambda msg, **_kw: printed.append(str(msg)),
            ),
            patch(
                "ralph.adapters.cli.typer_app.asyncio.run",
                return_value=0,
            ),
        ):
            _run_orchestrator(config)

        warning_found = any("Warning" in msg and "permissive" in msg for msg in printed)
        assert not warning_found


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


class TestQuietFlag:
    """Tests for --quiet flag."""

    def test_run_accepts_quiet_flag(self) -> None:
        """The --quiet/-q flag should be available on the run command."""
        result = subprocess.run(
            [sys.executable, "-m", "ralph", "run", "--help"],
            capture_output=True,
            text=True,
            timeout=10,
            env={**os.environ, "NO_COLOR": "1"},
        )
        assert result.returncode == 0
        assert "--quiet" in _strip_ansi(result.stdout)

    def test_run_quiet_short_flag(self) -> None:
        """The -q short flag should be available."""
        result = subprocess.run(
            [sys.executable, "-m", "ralph", "run", "--help"],
            capture_output=True,
            text=True,
            timeout=10,
            env={**os.environ, "NO_COLOR": "1"},
        )
        assert "-q" in _strip_ansi(result.stdout)


class TestOutputFormatWiring:
    """Tests for output_format forwarding to backend."""

    def test_output_format_forwarded_to_backend(self, tmp_path: Path) -> None:
        """output_format from config is passed to get_backend."""
        from unittest.mock import patch

        from ralph.adapters.cli.typer_app import _run_orchestrator
        from ralph.ports.config import OrchestratorConfig, PhaseConfig

        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("# Test")

        config = OrchestratorConfig(
            phases=(PhaseConfig(id="test", prompt=prompt_file, name="Test", max_iterations=1),),
            backend_name="claude",
            backend_command="echo",
            backend_flags=(),
            backend_output_format="stream-json",
            max_iterations=1,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
            output_dir=tmp_path / "output",
        )

        captured_kwargs: dict = {}

        original_get_backend = None
        import ralph.adapters.backends as backends_mod

        original_get_backend = backends_mod.get_backend

        def mock_get_backend(*args, **kwargs):
            captured_kwargs.update(kwargs)
            return original_get_backend(
                *args,
                **{k: v for k, v in kwargs.items() if k != "output_format"},
                output_format="text",
            )

        with (
            patch.object(
                __import__("ralph.adapters.cli.typer_app", fromlist=["console"]).console,
                "print",
            ),
            patch(
                "ralph.adapters.cli.typer_app.asyncio.run",
                return_value=0,
            ),
            patch(
                "ralph.adapters.cli.typer_app.get_backend",
                side_effect=mock_get_backend,
            ),
        ):
            _run_orchestrator(config)

        assert captured_kwargs.get("output_format") == "stream-json"


class TestSkipVerificationFlag:
    """Tests for --skip-verification flag."""

    def test_run_accepts_skip_verification_flag(self) -> None:
        """The --skip-verification flag should be available on the run command."""
        result = subprocess.run(
            [sys.executable, "-m", "ralph", "run", "--help"],
            capture_output=True,
            text=True,
            timeout=10,
            env={**os.environ, "NO_COLOR": "1"},
        )
        assert result.returncode == 0
        assert "--skip-verification" in _strip_ansi(result.stdout)

    def test_exit_code_6_reported(self, tmp_path: Path) -> None:
        """Exit code 6 should report verification failure in run command."""
        from unittest.mock import patch

        from ralph.adapters.cli.typer_app import _run_orchestrator

        # Verify _run_orchestrator returns 6 when asyncio.run returns 6
        from ralph.ports.config import OrchestratorConfig, PhaseConfig

        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("# Test")

        config = OrchestratorConfig(
            phases=(PhaseConfig(id="test", prompt=prompt_file, name="Test", max_iterations=1),),
            backend_name="claude",
            backend_command="echo",
            backend_flags=(),
            max_iterations=1,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
            output_dir=tmp_path / "output",
        )

        with (
            patch.object(
                __import__("ralph.adapters.cli.typer_app", fromlist=["console"]).console,
                "print",
            ),
            patch(
                "ralph.adapters.cli.typer_app.asyncio.run",
                return_value=6,
            ),
        ):
            exit_code = _run_orchestrator(config)

        assert exit_code == 6
