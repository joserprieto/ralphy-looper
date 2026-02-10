"""E2E tests — Signal detection scenarios."""

from __future__ import annotations

from pathlib import Path

from tests.e2e.conftest import MOCK_DIR, _create_config, _run_ralph_cli


class TestE2ESignals:
    def test_phase_complete_advances_phase(self, e2e_project: Path) -> None:
        """PHASE_COMPLETE should advance to next phase."""
        config = _create_config(
            e2e_project,
            backend_command=str(MOCK_DIR / "success.sh"),
            num_phases=2,
        )
        output, exit_code = _run_ralph_cli("run", str(config))
        assert exit_code == 0, f"Expected exit 0, got {exit_code}. Output:\n{output}"
        # Both phases should complete
        assert "Completed" in output or "completed" in output.lower()
