"""E2E tests — Output streaming and --quiet flag."""

from __future__ import annotations

from pathlib import Path

from tests.e2e.conftest import MOCK_DIR, _create_config, _run_ralph_cli


class TestE2EStreaming:
    def test_streaming_output_visible(self, e2e_project: Path) -> None:
        """Backend stdout lines appear in CLI output (streaming enabled by default)."""
        config = _create_config(
            e2e_project,
            backend_command=str(MOCK_DIR / "streaming.sh"),
        )
        output, exit_code = _run_ralph_cli("run", str(config))
        assert exit_code == 0, f"Expected exit 0, got {exit_code}. Output: {output}"
        assert "Starting work..." in output
        assert "Processing step 1..." in output
        assert "Done!" in output

    def test_quiet_mode_suppresses_output(self, e2e_project: Path) -> None:
        """With --quiet, backend stdout lines do NOT appear in CLI output."""
        config = _create_config(
            e2e_project,
            backend_command=str(MOCK_DIR / "streaming.sh"),
        )
        output, exit_code = _run_ralph_cli("run", "--quiet", str(config))
        assert exit_code == 0, f"Expected exit 0, got {exit_code}. Output: {output}"
        # Status messages should still appear
        assert "Iteration" in output or "Ralph Loop" in output
        # But backend stdout should NOT appear
        assert "Processing step 1..." not in output
        assert "Processing step 2..." not in output
