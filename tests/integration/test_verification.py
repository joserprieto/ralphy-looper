"""
Integration tests for verification — uses real echo commands, no external LLM deps.

Tests the interaction between real components:
Orchestrator + BaseBackend (echo) + consensus logic + verification gate.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ralph.adapters.backends.subprocess import SubprocessBackend
from ralph.adapters.verification.backend_verifier import BackendVerifier
from ralph.app.orchestrator import Orchestrator
from ralph.ports.config import OrchestratorConfig, PhaseConfig
from ralph.ports.status import LoopPhaseState, LoopStatus
from tests.mothers.state_mother import StateMother
from tests.mothers.verification_mother import VerificationMother


def _echo_phase_complete_backend() -> SubprocessBackend:
    """Backend that echoes PHASE_COMPLETE via real subprocess."""
    return SubprocessBackend(
        name="echo-phase",
        command="echo",
        flags=("-n", "PHASE_COMPLETE"),
        prompt_mode="file",
    )


class TestVerificationIntegration:
    """Integration: Orchestrator + real echo backend + verification gate."""

    @pytest.fixture()
    def prompt_file(self, tmp_path: Path) -> Path:
        p = tmp_path / "prompts" / "phase.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("# Integration test prompt")
        return p

    def _make_config(
        self,
        tmp_path: Path,
        prompt_file: Path,
        *,
        verify_phases: bool = False,
        on_verification_failure: str = "retry",
        max_verification_retries: int = 2,
    ) -> OrchestratorConfig:
        return OrchestratorConfig(
            phases=(PhaseConfig(id="phase-01", prompt=prompt_file),),
            backend_name="echo",
            max_iterations=5,
            max_runtime_minutes=1,
            iteration_delay_seconds=0,
            backend_timeout_seconds=10,
            state_dir=tmp_path / "state",
            logs_dir=tmp_path / "logs",
            output_dir=tmp_path / "output",
            verify_phases=verify_phases,
            on_verification_failure=on_verification_failure,
            max_verification_retries=max_verification_retries,
        )

    async def test_echo_backend_with_passing_verifier(
        self, tmp_path: Path, prompt_file: Path
    ) -> None:
        """Real echo backend + fake verifier that passes → exit 0."""
        config = self._make_config(tmp_path, prompt_file, verify_phases=True)
        backend = _echo_phase_complete_backend()
        verifier = VerificationMother.fake_passing(name="v-integration")
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
            verifiers=[verifier],
        )
        exit_code = await orch.run()
        assert exit_code == 0
        assert verifier.call_count == 1

    async def test_echo_backend_with_failing_verifier_aborts(
        self, tmp_path: Path, prompt_file: Path
    ) -> None:
        """Real echo backend + failing verifier + abort policy → exit 6."""
        config = self._make_config(
            tmp_path,
            prompt_file,
            verify_phases=True,
            on_verification_failure="abort",
        )
        backend = _echo_phase_complete_backend()
        verifier = VerificationMother.fake_failing(name="v-int-fail")
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
            verifiers=[verifier],
        )
        exit_code = await orch.run()
        assert exit_code == 6

    async def test_verification_emits_verifying_status(
        self, tmp_path: Path, prompt_file: Path
    ) -> None:
        """Status callback receives VERIFYING state during integration."""
        config = self._make_config(tmp_path, prompt_file, verify_phases=True)
        backend = _echo_phase_complete_backend()
        verifier = VerificationMother.fake_passing(name="v-int-status")
        state_mgr = StateMother.fake_manager()
        statuses: list[LoopStatus] = []

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
            verifiers=[verifier],
            on_status_change=lambda s: statuses.append(s),
        )
        await orch.run()
        states = [s.state for s in statuses]
        assert LoopPhaseState.VERIFYING in states

    async def test_no_verifiers_backward_compat(self, tmp_path: Path, prompt_file: Path) -> None:
        """Without verifiers, echo backend still works normally (backward compat)."""
        config = self._make_config(tmp_path, prompt_file)
        backend = _echo_phase_complete_backend()
        state_mgr = StateMother.fake_manager()

        orch = Orchestrator(config=config, backend=backend, state_manager=state_mgr)
        exit_code = await orch.run()
        assert exit_code == 0


class TestBackendVerifierIntegration:
    """Integration: BackendVerifier wrapping a real echo backend."""

    async def test_backend_verifier_with_echo_no_marker(self, tmp_path: Path) -> None:
        """Real echo backend outputs no VERIFICATION_RESULT marker → fails parse."""
        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("# Test")
        phase = PhaseConfig(id="test", prompt=prompt_file)
        backend = _echo_phase_complete_backend()
        verifier = BackendVerifier(backend, timeout=10)

        result = await verifier.verify(phase, "some output")
        # Echo outputs "PHASE_COMPLETE" which has no VERIFICATION_RESULT marker
        assert result.passed is False
        assert result.verifier_name == "verifier-echo-phase"
