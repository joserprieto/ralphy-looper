"""
VerificationMother — Fake verifiers and factory methods for testing.

Provides FakeVerifier (async, satisfies VerificationPort via structural typing)
and VerificationMother with factory methods for common scenarios.
"""

from __future__ import annotations

from faker import Faker

from ralph.ports.config import PhaseConfig
from ralph.ports.verification import VerificationResult

_fake = Faker()


class FakeVerifier:
    """
    Fake async verifier for testing.

    Satisfies VerificationPort protocol via structural typing.
    Returns pre-configured results without executing real backends.
    """

    def __init__(
        self,
        *,
        name: str | None = None,
        passed: bool = True,
        reason: str | None = None,
        details: list[str] | None = None,
        results: list[VerificationResult] | None = None,
    ) -> None:
        self._name = name or f"verifier-fake-{_fake.slug()}"
        self._passed = passed
        self._reason = reason or ("All checks passed" if passed else "Verification failed")
        self._details = details or []
        self._results = list(results) if results else []
        self._call_count = 0

    @property
    def name(self) -> str:
        return self._name

    async def verify(self, phase: PhaseConfig, output: str) -> VerificationResult:
        if self._results and self._call_count < len(self._results):
            result = self._results[self._call_count]
            self._call_count += 1
            return result
        self._call_count += 1
        return VerificationResult(
            passed=self._passed,
            reason=self._reason,
            details=self._details,
            verifier_name=self._name,
        )

    @property
    def call_count(self) -> int:
        return self._call_count


class VerificationMother:
    """Factory methods for verification test objects."""

    @staticmethod
    def fake_passing(*, name: str | None = None) -> FakeVerifier:
        """Create a verifier that always passes."""
        return FakeVerifier(name=name or "verifier-pass", passed=True)

    @staticmethod
    def fake_failing(
        *,
        name: str | None = None,
        reason: str = "Verification failed",
        details: list[str] | None = None,
    ) -> FakeVerifier:
        """Create a verifier that always fails."""
        return FakeVerifier(
            name=name or "verifier-fail",
            passed=False,
            reason=reason,
            details=details or ["Some check failed"],
        )

    @staticmethod
    def fake_with_results(
        results: list[VerificationResult],
        *,
        name: str | None = None,
    ) -> FakeVerifier:
        """Create a verifier with per-call results."""
        return FakeVerifier(name=name, results=results)

    @staticmethod
    def result_passed(
        *,
        reason: str = "All checks passed",
        verifier_name: str = "",
    ) -> VerificationResult:
        """Create a passing VerificationResult."""
        return VerificationResult(
            passed=True,
            reason=reason,
            verifier_name=verifier_name,
        )

    @staticmethod
    def result_failed(
        *,
        reason: str = "Verification failed",
        details: list[str] | None = None,
        verifier_name: str = "",
    ) -> VerificationResult:
        """Create a failing VerificationResult."""
        return VerificationResult(
            passed=False,
            reason=reason,
            details=details or [],
            verifier_name=verifier_name,
        )
