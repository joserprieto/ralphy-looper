"""E2E tests — Error handling scenarios."""

from __future__ import annotations

from pathlib import Path

from tests.e2e.conftest import MOCK_DIR, _create_config, _run_ralph_cli


class TestE2EErrorHandling:
    def test_consecutive_errors_abort(self, e2e_project: Path) -> None:
        """3 consecutive errors should abort with exit code 4."""
        config = _create_config(
            e2e_project,
            backend_command=str(MOCK_DIR / "error.sh"),
            max_consecutive_errors=3,
            max_iterations=10,
        )
        output, exit_code = _run_ralph_cli("run", str(config))
        assert exit_code == 4, f"Expected exit 4, got {exit_code}. Output: {output}"

    def test_max_iterations_reached(self, e2e_project: Path) -> None:
        """No signal within max_iterations exits 1."""
        # Create a backend that outputs something but no signal
        no_signal = e2e_project / "no_signal.sh"
        no_signal.write_text("#!/bin/bash\necho 'working...'\nexit 0\n")
        no_signal.chmod(0o755)

        config = _create_config(
            e2e_project,
            backend_command=str(no_signal),
            max_iterations=2,
        )
        output, exit_code = _run_ralph_cli("run", str(config))
        assert exit_code == 1, f"Expected exit 1, got {exit_code}. Output: {output}"
