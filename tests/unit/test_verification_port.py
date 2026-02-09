"""Unit tests for VerificationResult and VerificationPort."""

from __future__ import annotations

import dataclasses

from ralph.ports.verification import VerificationPort, VerificationResult


class TestVerificationResult:
    """Tests for VerificationResult dataclass."""

    def test_is_frozen(self) -> None:
        """VerificationResult should be immutable."""
        result = VerificationResult(passed=True, reason="ok")
        with __import__("pytest").raises(dataclasses.FrozenInstanceError):
            result.passed = False  # type: ignore[misc]

    def test_defaults(self) -> None:
        """Default fields should have sensible values."""
        result = VerificationResult(passed=True, reason="All checks passed")
        assert result.passed is True
        assert result.reason == "All checks passed"
        assert result.details == []
        assert result.verifier_name == ""

    def test_with_details(self) -> None:
        """Details list should be preserved."""
        details = ["check1 passed", "check2 failed"]
        result = VerificationResult(
            passed=False,
            reason="Some checks failed",
            details=details,
            verifier_name="verifier-claude",
        )
        assert result.passed is False
        assert result.reason == "Some checks failed"
        assert result.details == details
        assert result.verifier_name == "verifier-claude"

    def test_verifier_name_default_is_empty(self) -> None:
        """verifier_name defaults to empty string."""
        result = VerificationResult(passed=True, reason="ok")
        assert result.verifier_name == ""

    def test_details_default_is_independent(self) -> None:
        """Each instance gets its own details list (no shared mutable default)."""
        r1 = VerificationResult(passed=True, reason="a")
        r2 = VerificationResult(passed=True, reason="b")
        assert r1.details is not r2.details


class TestVerificationPortProtocol:
    """Tests for VerificationPort protocol shape."""

    def test_protocol_has_name_property(self) -> None:
        """VerificationPort requires a 'name' property."""
        members = dir(VerificationPort)
        assert "name" in members

    def test_protocol_has_verify_method(self) -> None:
        """VerificationPort requires a 'verify' method."""
        assert hasattr(VerificationPort, "verify")
        assert callable(getattr(VerificationPort, "verify", None))
