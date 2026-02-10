"""
Integration tests for Orchestrator.

Uses real echo commands — no external LLM deps.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.adapters.backends.subprocess import SubprocessBackend
from ralph.app.orchestrator import Orchestrator
from ralph.ports.config import OrchestratorConfig, PhaseConfig
from tests.mothers.state_mother import StateMother


def _echo_signal_backend() -> SubprocessBackend:
    """Backend that echoes PHASE_COMPLETE."""
    return SubprocessBackend(
        name="echo-signal",
        command="echo",
        flags=("-n", "PHASE_COMPLETE"),
        prompt_mode="file",
    )


def _echo_loop_complete_backend() -> SubprocessBackend:
    """Backend that echoes LOOP_COMPLETE."""
    return SubprocessBackend(
        name="echo-loop",
        command="echo",
        flags=("-n", "LOOP_COMPLETE"),
        prompt_mode="file",
    )


class TestOrchestratorIntegration:
    @pytest.fixture
    def prompt_file(self, tmp_path: Path) -> Path:
        p = tmp_path / "prompts" / "phase.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("integration test prompt")
        return p

    def _make_config(
        self,
        tmp_path: Path,
        prompt_file: Path,
        *,
        phases: tuple[PhaseConfig, ...] | None = None,
    ) -> OrchestratorConfig:
        return OrchestratorConfig(
            phases=phases or (PhaseConfig(id="phase-01", prompt=prompt_file),),
            backend_name="echo",
            max_iterations=5,
            max_runtime_minutes=1,
            iteration_delay_seconds=0,
            backend_timeout_seconds=10,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
            output_dir=tmp_path / "output",
        )

    async def test_full_loop_with_echo(self, tmp_path: Path, prompt_file: Path) -> None:
        config = self._make_config(tmp_path, prompt_file)
        backend = _echo_loop_complete_backend()
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(config=config, backend=backend, state_manager=state_mgr)
        exit_code = await orch.run()
        assert exit_code == 0

    async def test_phase_complete_signal(self, tmp_path: Path, prompt_file: Path) -> None:
        config = self._make_config(tmp_path, prompt_file)
        backend = _echo_signal_backend()
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(config=config, backend=backend, state_manager=state_mgr)
        exit_code = await orch.run()
        assert exit_code == 0

    async def test_multi_phase(self, tmp_path: Path, prompt_file: Path) -> None:
        config = self._make_config(
            tmp_path,
            prompt_file,
            phases=(
                PhaseConfig(id="phase-01", prompt=prompt_file),
                PhaseConfig(id="phase-02", prompt=prompt_file),
            ),
        )
        backend = _echo_signal_backend()
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(config=config, backend=backend, state_manager=state_mgr)
        exit_code = await orch.run()
        assert exit_code == 0
