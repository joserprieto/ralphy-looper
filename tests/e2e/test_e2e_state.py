"""E2E tests — State persistence scenarios."""

from __future__ import annotations

import json
from pathlib import Path

from tests.e2e.conftest import MOCK_DIR, _create_config, _run_ralph_cli


class TestE2EState:
    def test_state_saved_after_iteration(self, e2e_project: Path) -> None:
        """State file should exist after running."""
        config = _create_config(
            e2e_project,
            backend_command=str(MOCK_DIR / "success.sh"),
        )
        _run_ralph_cli("run", str(config))

        state_file = e2e_project / "state" / "state.json"
        assert state_file.exists(), "State file should be created"

    def test_reset_clears_state(self, e2e_project: Path) -> None:
        """ralph reset --force should clear state."""
        config = _create_config(
            e2e_project,
            backend_command=str(MOCK_DIR / "success.sh"),
        )
        # First run to create state
        _run_ralph_cli("run", str(config))
        state_file = e2e_project / "state" / "state.json"
        assert state_file.exists()

        # Reset
        output, exit_code = _run_ralph_cli("reset", str(config), "--force")
        assert exit_code == 0, f"Reset failed: {output}"

        # State file still exists but is reset to initial values
        assert state_file.exists(), "State file should still exist"
        data = json.loads(state_file.read_text())
        assert data["phase_index"] == 0, "Phase index should be reset to 0"
        assert data["iteration"] == 1, "Iteration should be reset to 1"

    def test_logs_created(self, e2e_project: Path) -> None:
        """Log files should be created after running."""
        config = _create_config(
            e2e_project,
            backend_command=str(MOCK_DIR / "success.sh"),
        )
        _run_ralph_cli("run", str(config))

        log_files = list((e2e_project / "logs").glob("*.log"))
        assert len(log_files) > 0, "At least one log file should be created"
