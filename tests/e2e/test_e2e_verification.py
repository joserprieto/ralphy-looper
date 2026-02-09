"""E2E tests — Verification scenarios (mocked backends)."""

from __future__ import annotations

from pathlib import Path

from ralph.app.orchestrator import Orchestrator
from ralph.ports.status import LoopPhaseState, LoopStatus
from ralph.ports.verification import VerificationResult
from tests.mothers.backend_mother import FakeBackend
from tests.mothers.config_mother import ConfigMother
from tests.mothers.state_mother import FakeStateManager
from tests.mothers.verification_mother import FakeVerifier, VerificationMother


class TestE2EVerificationPass:
    """Full loop with verification enabled — all passes."""

    async def test_single_phase_verification_pass(self, tmp_path: Path) -> None:
        """Single phase with verification passes and completes normally."""
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Do work")
        phase = ConfigMother.phase(prompt=prompt)
        config = ConfigMother.config(
            phases=(phase,),
            verify_phases=True,
            verification_consensus="all",
            health_check_interval_seconds=99999,
        )
        backend = FakeBackend(output="done PHASE_COMPLETE")
        verifier = VerificationMother.fake_passing(name="v-e2e")
        state_mgr = FakeStateManager()
        statuses: list[LoopStatus] = []

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
            verifiers=[verifier],
            on_status_change=lambda s: statuses.append(s),
        )
        result = await orch.run()
        assert result == 0
        assert verifier.call_count == 1
        states = [s.state for s in statuses]
        assert LoopPhaseState.EXECUTING in states
        assert LoopPhaseState.VERIFYING in states
        assert LoopPhaseState.COMPLETED in states

    async def test_multi_phase_all_verified(self, tmp_path: Path) -> None:
        """Multiple phases each verified successfully."""
        p1 = tmp_path / "p1.md"
        p1.write_text("# Phase 1")
        p2 = tmp_path / "p2.md"
        p2.write_text("# Phase 2")
        phase1 = ConfigMother.phase(id="phase-01", prompt=p1)
        phase2 = ConfigMother.phase(id="phase-02", prompt=p2)
        config = ConfigMother.config(
            phases=(phase1, phase2),
            verify_phases=True,
            health_check_interval_seconds=99999,
        )
        backend = FakeBackend(output="done PHASE_COMPLETE")
        verifier = VerificationMother.fake_passing(name="v-multi")
        state_mgr = FakeStateManager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
            verifiers=[verifier],
        )
        result = await orch.run()
        assert result == 0
        # Verifier called once per phase
        assert verifier.call_count == 2


class TestE2EVerificationFailRetryPass:
    """Verification fails, then passes after retry with feedback."""

    async def test_retry_then_pass(self, tmp_path: Path) -> None:
        """Phase fails verification, retries with feedback, then passes."""
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Build feature")
        phase = ConfigMother.phase(prompt=prompt)
        config = ConfigMother.config(
            phases=(phase,),
            verify_phases=True,
            on_verification_failure="retry",
            max_verification_retries=2,
            health_check_interval_seconds=99999,
        )
        # Backend: first outputs PHASE_COMPLETE, second also outputs PHASE_COMPLETE
        backend = FakeBackend(
            responses=[
                ("initial work PHASE_COMPLETE", 0),
                ("fixed work PHASE_COMPLETE", 0),
            ]
        )
        # Verifier: first fails, second passes
        verifier = FakeVerifier(
            name="v-retry",
            results=[
                VerificationResult(
                    passed=False,
                    reason="Tests fail",
                    details=["test_main FAILED"],
                    verifier_name="v-retry",
                ),
                VerificationResult(
                    passed=True,
                    reason="All good",
                    verifier_name="v-retry",
                ),
            ],
        )
        state_mgr = FakeStateManager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
            verifiers=[verifier],
        )
        result = await orch.run()
        assert result == 0
        assert backend.call_count == 2
        assert verifier.call_count == 2


class TestE2EVerificationAbort:
    """Verification fails with abort — exits with code 6."""

    async def test_abort_on_failure(self, tmp_path: Path) -> None:
        """With abort policy, first verification failure exits 6."""
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Do work")
        phase = ConfigMother.phase(prompt=prompt)
        config = ConfigMother.config(
            phases=(phase,),
            verify_phases=True,
            on_verification_failure="abort",
            health_check_interval_seconds=99999,
        )
        backend = FakeBackend(output="work PHASE_COMPLETE")
        verifier = VerificationMother.fake_failing(name="v-abort")
        state_mgr = FakeStateManager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
            verifiers=[verifier],
        )
        result = await orch.run()
        assert result == 6


class TestE2EVerificationMaxRetriesExhausted:
    """Verification always fails — max retries exhausted."""

    async def test_max_retries_exhausted(self, tmp_path: Path) -> None:
        """After max retries, exit code 6."""
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Do work")
        phase = ConfigMother.phase(prompt=prompt)
        config = ConfigMother.config(
            phases=(phase,),
            verify_phases=True,
            on_verification_failure="retry",
            max_verification_retries=1,
            health_check_interval_seconds=99999,
        )
        # Backend always completes
        backend = FakeBackend(output="work PHASE_COMPLETE")
        # Verifier always fails
        verifier = VerificationMother.fake_failing(name="v-always-fail")
        state_mgr = FakeStateManager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
            verifiers=[verifier],
        )
        result = await orch.run()
        assert result == 6
        # 1 initial + 1 retry = 2
        assert verifier.call_count == 2


class TestE2EVerificationSkip:
    """Skip verification flag bypasses all checks."""

    async def test_skip_verification(self, tmp_path: Path) -> None:
        """With skip_verification=True, failing verifiers are not called."""
        prompt = tmp_path / "prompt.md"
        prompt.write_text("# Do work")
        phase = ConfigMother.phase(prompt=prompt)
        config = ConfigMother.config(
            phases=(phase,),
            verify_phases=True,
            health_check_interval_seconds=99999,
        )
        backend = FakeBackend(output="work PHASE_COMPLETE")
        verifier = VerificationMother.fake_failing(name="v-skip")
        state_mgr = FakeStateManager()

        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
            verifiers=[verifier],
            skip_verification=True,
        )
        result = await orch.run()
        assert result == 0
        assert verifier.call_count == 0
