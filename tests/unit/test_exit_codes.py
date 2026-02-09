"""
Tests for all exit codes.

Ensures every documented exit code can be triggered.
"""

from __future__ import annotations

from pathlib import Path

from ralph.app.orchestrator import Orchestrator
from tests.mothers.backend_mother import BackendMother
from tests.mothers.config_mother import ConfigMother
from tests.mothers.state_mother import StateMother


class TestExitCodes:
    def _make_orchestrator(
        self, tmp_path: Path, backend: object, **config_kwargs: object
    ) -> Orchestrator:
        prompt = tmp_path / "prompt.md"
        prompt.write_text("test")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt, max_iterations=10),),
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
            **config_kwargs,  # type: ignore[arg-type]
        )
        return Orchestrator(
            config=config,
            backend=backend,  # type: ignore[arg-type]
            state_manager=StateMother.fake_manager(),
        )

    async def test_exit_code_0_loop_complete(self, tmp_path: Path) -> None:
        backend = BackendMother.fake(output="LOOP_COMPLETE")
        orch = self._make_orchestrator(tmp_path, backend)
        assert await orch.run() == 0

    async def test_exit_code_1_max_iterations(self, tmp_path: Path) -> None:
        backend = BackendMother.fake(output="no signal")
        orch = self._make_orchestrator(tmp_path, backend, max_iterations=2)
        assert await orch.run() == 1

    async def test_exit_code_4_consecutive_errors(self, tmp_path: Path) -> None:
        backend = BackendMother.fake_failing()
        orch = self._make_orchestrator(tmp_path, backend)
        assert await orch.run() == 4

    async def test_exit_code_130_shutdown(self, tmp_path: Path) -> None:
        backend = BackendMother.fake(output="no signal")
        orch = self._make_orchestrator(tmp_path, backend)
        orch._shutdown_requested = True  # noqa: SLF001
        assert await orch.run() == 130
