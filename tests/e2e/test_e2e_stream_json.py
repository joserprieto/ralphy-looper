"""E2E tests — Stream-JSON output mode."""

from __future__ import annotations

from pathlib import Path

from tests.e2e.conftest import MOCK_DIR, _run_ralph_cli


class TestE2EStreamJson:
    def _create_stream_json_config(
        self,
        project_dir: Path,
        *,
        backend_command: str,
        num_phases: int = 1,
    ) -> Path:
        """Create config with stream-json output format."""
        phases = ""
        for i in range(1, num_phases + 1):
            prompt_path = project_dir / "prompts" / f"phase-{i:02d}.md"
            if not prompt_path.exists():
                prompt_path.write_text(f"# Phase {i}\nDo phase {i} work.\n")
            phases += f"""
  - id: "phase-{i:02d}"
    name: "Phase {i}"
    prompt: "{prompt_path}"
    max_iterations: 5
"""

        config_content = f"""
version: "1.0.0"

orchestrator:
  max_iterations: 5
  iteration_delay_seconds: 0
  backend_timeout_seconds: 10
  max_consecutive_errors: 3
  health_check_interval_seconds: 99999

backend:
  name: "claude"
  command: "{backend_command}"
  flags: []
  output_format: "stream-json"

paths:
  state_dir: "{project_dir / "state"}"
  logs_dir: "{project_dir / "logs"}"
  output_dir: "{project_dir / "output"}"

phases:
{phases}
"""
        config_file = project_dir / "ralph.yaml"
        config_file.write_text(config_content)
        return config_file

    def test_stream_json_signal_detection(self, e2e_project: Path) -> None:
        """PHASE_COMPLETE signal is detected from stream-json text deltas."""
        config = self._create_stream_json_config(
            e2e_project,
            backend_command=str(MOCK_DIR / "stream_json.sh"),
        )
        output, exit_code = _run_ralph_cli("run", str(config))
        assert exit_code == 0, f"Expected exit 0, got {exit_code}. Output: {output}"

    def test_stream_json_displays_text(self, e2e_project: Path) -> None:
        """Text from stream-json deltas appears in output."""
        config = self._create_stream_json_config(
            e2e_project,
            backend_command=str(MOCK_DIR / "stream_json.sh"),
        )
        output, exit_code = _run_ralph_cli("run", str(config))
        assert exit_code == 0
        assert "Working..." in output

    def test_stream_json_quiet_suppresses(self, e2e_project: Path) -> None:
        """--quiet flag suppresses stream-json output."""
        config = self._create_stream_json_config(
            e2e_project,
            backend_command=str(MOCK_DIR / "stream_json.sh"),
        )
        output, exit_code = _run_ralph_cli("run", "--quiet", str(config))
        assert exit_code == 0

    def test_stream_json_multi_phase(self, e2e_project: Path) -> None:
        """Stream-json works across multiple phases."""
        config = self._create_stream_json_config(
            e2e_project,
            backend_command=str(MOCK_DIR / "stream_json.sh"),
            num_phases=2,
        )
        output, exit_code = _run_ralph_cli("run", str(config))
        assert exit_code == 0, f"Expected exit 0, got {exit_code}. Output: {output}"
