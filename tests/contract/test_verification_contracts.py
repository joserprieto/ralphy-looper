"""
Contract tests — Verify verification implementations satisfy VerificationPort.

Ensures structural typing compliance for both FakeVerifier and BackendVerifier.
"""

from __future__ import annotations

import inspect

from ralph.adapters.verification.backend_verifier import BackendVerifier
from tests.mothers.backend_mother import FakeBackend
from tests.mothers.verification_mother import FakeVerifier


class TestVerificationContracts:
    """Verify verifiers satisfy VerificationPort protocol."""

    def _verify_verification_protocol(self, verifier: object) -> None:
        """Check that verifier has name property and async verify method."""
        assert hasattr(verifier, "name")
        assert isinstance(verifier.name, str)  # type: ignore[union-attr]
        assert hasattr(verifier, "verify")
        assert callable(verifier.verify)  # type: ignore[union-attr]

    def test_fake_verifier_satisfies_protocol(self) -> None:
        """FakeVerifier satisfies VerificationPort via structural typing."""
        verifier = FakeVerifier(passed=True)
        self._verify_verification_protocol(verifier)

    def test_backend_verifier_satisfies_protocol(self) -> None:
        """BackendVerifier satisfies VerificationPort via structural typing."""
        backend = FakeBackend(name="test")
        verifier = BackendVerifier(backend)
        self._verify_verification_protocol(verifier)

    def test_fake_verifier_verify_is_async(self) -> None:
        """FakeVerifier.verify must be a coroutine function."""
        assert inspect.iscoroutinefunction(FakeVerifier.verify)

    def test_backend_verifier_verify_is_async(self) -> None:
        """BackendVerifier.verify must be a coroutine function."""
        assert inspect.iscoroutinefunction(BackendVerifier.verify)
