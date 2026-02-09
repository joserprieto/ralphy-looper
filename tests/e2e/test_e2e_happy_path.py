"""E2E tests — Happy path scenarios."""

from __future__ import annotations

from pathlib import Path

from tests.e2e.conftest import MOCK_DIR, _create_config, _run_ralph_cli


class TestE2EHappyPath:
    def test_single_phase_completes(self, e2e_project: Path) -> None:
        """Single phase with PHASE_COMPLETE signal exits 0."""
        config = _create_config(
            e2e_project,
            backend_command=str(MOCK_DIR / "success.sh"),
        )
        output, exit_code = _run_ralph_cli("run", str(config))
        assert exit_code == 0, f"Expected exit 0, got {exit_code}. Output: {output}"

    def test_loop_complete_signal(self, e2e_project: Path) -> None:
        """LOOP_COMPLETE signal exits 0."""
        config = _create_config(
            e2e_project,
            backend_command=str(MOCK_DIR / "loop_complete.sh"),
        )
        output, exit_code = _run_ralph_cli("run", str(config))
        assert exit_code == 0, f"Expected exit 0, got {exit_code}. Output: {output}"

    def test_multi_phase_completes(self, e2e_project: Path) -> None:
        """Multiple phases complete sequentially."""
        config = _create_config(
            e2e_project,
            backend_command=str(MOCK_DIR / "multi_phase.sh"),
            num_phases=2,
        )
        output, exit_code = _run_ralph_cli("run", str(config))
        assert exit_code == 0, f"Expected exit 0, got {exit_code}. Output: {output}"
