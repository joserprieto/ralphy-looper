"""
Integration tests for AsyncOrchestrator.

Uses real echo commands — no external LLM deps.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.adapters.backends.async_base import AsyncBaseBackend
from ralph.app.async_orchestrator import AsyncOrchestrator
from ralph.ports.config import OrchestratorConfig, PhaseConfig
from tests.mothers.state_mother import StateMother


class EchoSignalBackend(AsyncBaseBackend):
    """Backend that echoes a signal string."""

    _name = "echo-signal"
    _default_command = "echo"
    _default_flags = ("-n", "PHASE_COMPLETE")
    _default_prompt_mode = "file"


class EchoLoopCompleteBackend(AsyncBaseBackend):
    """Backend that echoes LOOP_COMPLETE."""

    _name = "echo-loop"
    _default_command = "echo"
    _default_flags = ("-n", "LOOP_COMPLETE")
    _default_prompt_mode = "file"


class TestAsyncOrchestratorIntegration:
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

    async def test_full_async_loop_with_echo(self, tmp_path: Path, prompt_file: Path) -> None:
        config = self._make_config(tmp_path, prompt_file)
        backend = EchoLoopCompleteBackend()
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(config=config, backend=backend, state_manager=state_mgr)
        exit_code = await orch.run()
        assert exit_code == 0

    async def test_async_loop_phase_complete_signal(
        self, tmp_path: Path, prompt_file: Path
    ) -> None:
        config = self._make_config(tmp_path, prompt_file)
        backend = EchoSignalBackend()
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(config=config, backend=backend, state_manager=state_mgr)
        exit_code = await orch.run()
        assert exit_code == 0

    async def test_async_loop_multi_phase(self, tmp_path: Path, prompt_file: Path) -> None:
        config = self._make_config(
            tmp_path,
            prompt_file,
            phases=(
                PhaseConfig(id="phase-01", prompt=prompt_file),
                PhaseConfig(id="phase-02", prompt=prompt_file),
            ),
        )
        backend = EchoSignalBackend()
        state_mgr = StateMother.fake_manager()

        orch = AsyncOrchestrator(config=config, backend=backend, state_manager=state_mgr)
        exit_code = await orch.run()
        assert exit_code == 0
