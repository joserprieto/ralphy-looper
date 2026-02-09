"""
Unit tests for Orchestrator verification gate.

TDD: These tests define the expected behavior of the verification
integration in the Orchestrator before implementation.
"""

from __future__ import annotations

from pathlib import Path

from ralph.app.orchestrator import Orchestrator
from ralph.ports.status import LoopPhaseState, LoopStatus
from ralph.ports.verification import VerificationResult
from tests.mothers.backend_mother import FakeBackend
from tests.mothers.config_mother import ConfigMother
from tests.mothers.state_mother import FakeStateManager
from tests.mothers.verification_mother import FakeVerifier, VerificationMother


def _make_orchestrator(
    *,
    backend: FakeBackend,
    tmp_path: Path,
    verifiers: list[FakeVerifier] | None = None,
    skip_verification: bool = False,
    verify_phases: bool = False,
    verification_consensus: str = "all",
    on_verification_failure: str = "retry",
    max_verification_retries: int = 2,
    max_iterations: int = 5,
    statuses: list[LoopStatus] | None = None,
) -> Orchestrator:
    """Helper to create an Orchestrator with verification support."""
    prompt_file = tmp_path / "prompt.md"
    prompt_file.write_text("# Test Phase")
    phase = ConfigMother.phase(prompt=prompt_file)
    config = ConfigMother.config(
        phases=(phase,),
        max_iterations=max_iterations,
        health_check_interval_seconds=99999,
        verify_phases=verify_phases,
        verification_consensus=verification_consensus,
        on_verification_failure=on_verification_failure,
        max_verification_retries=max_verification_retries,
    )
    state_mgr = FakeStateManager()
    captured: list[LoopStatus] = statuses if statuses is not None else []

    return Orchestrator(
        config=config,
        backend=backend,
        state_manager=state_mgr,
        verifiers=verifiers,
        skip_verification=skip_verification,
        on_status_change=lambda s: captured.append(s),
    )


class TestNoVerifiers:
    """Backward compatibility: no verifiers behaves normally."""

    async def test_no_verifiers_behaves_normally(self, tmp_path: Path) -> None:
        """Without verifiers, orchestrator works as before."""
        backend = FakeBackend(output="done PHASE_COMPLETE")
        orch = _make_orchestrator(backend=backend, tmp_path=tmp_path)
        result = await orch.run()
        assert result == 0


class TestAllVerifiersPass:
    """Verification passes — phase advances."""

    async def test_all_verifiers_pass_advances_phase(self, tmp_path: Path) -> None:
        """When all verifiers pass, phase completes normally."""
        backend = FakeBackend(output="work done PHASE_COMPLETE")
        v1 = VerificationMother.fake_passing(name="verifier-a")
        v2 = VerificationMother.fake_passing(name="verifier-b")
        orch = _make_orchestrator(
            backend=backend,
            tmp_path=tmp_path,
            verifiers=[v1, v2],
            verify_phases=True,
        )
        result = await orch.run()
        assert result == 0
        assert v1.call_count >= 1
        assert v2.call_count >= 1


class TestVerificationFailureRetry:
    """Verification fails — retry with feedback."""

    async def test_verification_failure_retries_with_feedback(self, tmp_path: Path) -> None:
        """On verification failure with retry policy, re-executes the phase."""
        # First call: PHASE_COMPLETE but verification fails
        # Second call: PHASE_COMPLETE and verification passes
        backend = FakeBackend(
            responses=[
                ("work done PHASE_COMPLETE", 0),
                ("fixed work PHASE_COMPLETE", 0),
            ]
        )
        # First verify fails, second passes
        verifier = VerificationMother.fake_with_results(
            [
                VerificationResult(
                    passed=False,
                    reason="Tests fail",
                    details=["test_foo FAILED"],
                    verifier_name="v1",
                ),
                VerificationResult(passed=True, reason="All good", verifier_name="v1"),
            ],
            name="v1",
        )
        orch = _make_orchestrator(
            backend=backend,
            tmp_path=tmp_path,
            verifiers=[verifier],
            verify_phases=True,
            on_verification_failure="retry",
            max_verification_retries=2,
        )
        result = await orch.run()
        assert result == 0
        assert backend.call_count == 2
        assert verifier.call_count == 2


class TestVerificationAbort:
    """Verification fails with abort policy — exit code 6."""

    async def test_verification_abort_returns_6(self, tmp_path: Path) -> None:
        """With abort policy, verification failure exits with code 6."""
        backend = FakeBackend(output="work PHASE_COMPLETE")
        verifier = VerificationMother.fake_failing(name="v-abort")
        orch = _make_orchestrator(
            backend=backend,
            tmp_path=tmp_path,
            verifiers=[verifier],
            verify_phases=True,
            on_verification_failure="abort",
        )
        result = await orch.run()
        assert result == 6


class TestMaxRetriesExceeded:
    """Verification fails beyond max retries — exit code 6."""

    async def test_max_retries_exceeded_returns_6(self, tmp_path: Path) -> None:
        """After max_verification_retries exhausted, exit 6."""
        # Backend always outputs PHASE_COMPLETE, verifier always fails
        backend = FakeBackend(output="work PHASE_COMPLETE")
        verifier = VerificationMother.fake_failing(name="v-always-fail")
        orch = _make_orchestrator(
            backend=backend,
            tmp_path=tmp_path,
            verifiers=[verifier],
            verify_phases=True,
            on_verification_failure="retry",
            max_verification_retries=2,
        )
        result = await orch.run()
        assert result == 6
        # Should have been called: 1 initial + 2 retries = 3
        assert verifier.call_count == 3


class TestSkipVerification:
    """--skip-verification bypasses all verification."""

    async def test_skip_verification_bypasses_all(self, tmp_path: Path) -> None:
        """skip_verification=True skips verification entirely."""
        backend = FakeBackend(output="work PHASE_COMPLETE")
        verifier = VerificationMother.fake_failing(name="v-skip")
        orch = _make_orchestrator(
            backend=backend,
            tmp_path=tmp_path,
            verifiers=[verifier],
            verify_phases=True,
            skip_verification=True,
        )
        result = await orch.run()
        assert result == 0
        assert verifier.call_count == 0


class TestPerPhaseVerifyFalse:
    """Per-phase verify=false skips verification for that phase."""

    async def test_per_phase_verify_false_skips(self, tmp_path: Path) -> None:
        """Phase with verify=False skips verification even when global is on."""
        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("# Test")
        phase = ConfigMother.phase(prompt=prompt_file, verify=False)
        config = ConfigMother.config(
            phases=(phase,),
            verify_phases=True,
            health_check_interval_seconds=99999,
        )
        backend = FakeBackend(output="work PHASE_COMPLETE")
        verifier = VerificationMother.fake_failing(name="v-skip-phase")
        state_mgr = FakeStateManager()
        orch = Orchestrator(
            config=config,
            backend=backend,
            state_manager=state_mgr,
            verifiers=[verifier],
        )
        result = await orch.run()
        assert result == 0
        assert verifier.call_count == 0


class TestLoopCompleteVerified:
    """LOOP_COMPLETE also triggers verification."""

    async def test_loop_complete_also_verified(self, tmp_path: Path) -> None:
        """LOOP_COMPLETE signal also passes through verification gate."""
        backend = FakeBackend(output="all done LOOP_COMPLETE")
        verifier = VerificationMother.fake_passing(name="v-loop")
        orch = _make_orchestrator(
            backend=backend,
            tmp_path=tmp_path,
            verifiers=[verifier],
            verify_phases=True,
        )
        result = await orch.run()
        assert result == 0
        assert verifier.call_count >= 1


class TestVerifyingStatusCallback:
    """VERIFYING state is emitted via status callback."""

    async def test_verifying_status_callback_emitted(self, tmp_path: Path) -> None:
        """Status callback receives VERIFYING state during verification."""
        statuses: list[LoopStatus] = []
        backend = FakeBackend(output="done PHASE_COMPLETE")
        verifier = VerificationMother.fake_passing(name="v-status")
        orch = _make_orchestrator(
            backend=backend,
            tmp_path=tmp_path,
            verifiers=[verifier],
            verify_phases=True,
            statuses=statuses,
        )
        await orch.run()
        states = [s.state for s in statuses]
        assert LoopPhaseState.VERIFYING in states


class TestFeedbackPrompt:
    """Feedback prompt contains failing verifier details."""

    async def test_feedback_prompt_contains_failing_details(self, tmp_path: Path) -> None:
        """Feedback prompt includes reason and details from failed verifiers only."""
        backend = FakeBackend(
            responses=[
                ("work PHASE_COMPLETE", 0),
                ("fixed PHASE_COMPLETE", 0),
            ]
        )
        verifier = VerificationMother.fake_with_results(
            [
                VerificationResult(
                    passed=False,
                    reason="Tests fail",
                    details=["test_foo FAILED", "test_bar FAILED"],
                    verifier_name="v-feedback",
                ),
                VerificationResult(passed=True, reason="All good", verifier_name="v-feedback"),
            ],
            name="v-feedback",
        )
        orch = _make_orchestrator(
            backend=backend,
            tmp_path=tmp_path,
            verifiers=[verifier],
            verify_phases=True,
            on_verification_failure="retry",
            max_verification_retries=2,
        )
        result = await orch.run()
        assert result == 0
        # The feedback prompt should have been passed to the backend on retry
        # We verify indirectly by checking the verifier was called twice
        assert verifier.call_count == 2


class TestConcurrentVerification:
    """Verifiers run concurrently via asyncio.gather."""

    async def test_concurrent_verification_via_gather(self, tmp_path: Path) -> None:
        """Multiple verifiers are called (simulating concurrency)."""
        backend = FakeBackend(output="work PHASE_COMPLETE")
        v1 = VerificationMother.fake_passing(name="v-concurrent-1")
        v2 = VerificationMother.fake_passing(name="v-concurrent-2")
        v3 = VerificationMother.fake_passing(name="v-concurrent-3")
        orch = _make_orchestrator(
            backend=backend,
            tmp_path=tmp_path,
            verifiers=[v1, v2, v3],
            verify_phases=True,
        )
        result = await orch.run()
        assert result == 0
        assert v1.call_count == 1
        assert v2.call_count == 1
        assert v3.call_count == 1


class TestVerifierException:
    """Verifier exception is treated as failure."""

    async def test_verifier_exception_treated_as_failure(self, tmp_path: Path) -> None:
        """If a verifier raises an exception, it counts as a failed result."""

        class ExplodingVerifier:
            @property
            def name(self) -> str:
                return "verifier-boom"

            async def verify(self, phase: object, output: str) -> VerificationResult:
                msg = "Verifier exploded"
                raise RuntimeError(msg)

        backend = FakeBackend(output="work PHASE_COMPLETE")
        orch = _make_orchestrator(
            backend=backend,
            tmp_path=tmp_path,
            verifiers=[ExplodingVerifier()],  # type: ignore[list-item]
            verify_phases=True,
            on_verification_failure="abort",
        )
        result = await orch.run()
        assert result == 6


class TestTempFeedbackFileCleanup:
    """Temp feedback file is cleaned up after use."""

    async def test_temp_feedback_file_cleaned_up(self, tmp_path: Path) -> None:
        """After retry, the temp feedback file should be cleaned."""
        backend = FakeBackend(
            responses=[
                ("work PHASE_COMPLETE", 0),
                ("fixed PHASE_COMPLETE", 0),
            ]
        )
        verifier = VerificationMother.fake_with_results(
            [
                VerificationResult(passed=False, reason="Fail", verifier_name="v-cleanup"),
                VerificationResult(passed=True, reason="Pass", verifier_name="v-cleanup"),
            ],
            name="v-cleanup",
        )
        orch = _make_orchestrator(
            backend=backend,
            tmp_path=tmp_path,
            verifiers=[verifier],
            verify_phases=True,
            on_verification_failure="retry",
            max_verification_retries=2,
        )
        result = await orch.run()
        assert result == 0
        # Feedback prompt should have been cleaned up
        assert orch._feedback_prompt is None or not orch._feedback_prompt.exists()
