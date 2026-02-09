"""Unit tests for consensus logic (resolve_min_pass, check_consensus)."""

from __future__ import annotations

import pytest

from ralph.ports.consensus import check_consensus, resolve_min_pass
from ralph.ports.verification import VerificationResult


class TestResolveMinPass:
    """Tests for resolve_min_pass()."""

    def test_all_consensus(self) -> None:
        """'all' requires all backends to pass."""
        assert resolve_min_pass(consensus="all", min_pass=None, num_backends=3) == 3

    def test_all_consensus_single(self) -> None:
        """'all' with 1 backend."""
        assert resolve_min_pass(consensus="all", min_pass=None, num_backends=1) == 1

    def test_majority_odd(self) -> None:
        """'majority' with 3 backends → floor(3/2)+1 = 2."""
        assert resolve_min_pass(consensus="majority", min_pass=None, num_backends=3) == 2

    def test_majority_five(self) -> None:
        """'majority' with 5 backends → floor(5/2)+1 = 3."""
        assert resolve_min_pass(consensus="majority", min_pass=None, num_backends=5) == 3

    def test_majority_even_raises(self) -> None:
        """'majority' with even number of backends raises ValueError."""
        with pytest.raises(ValueError, match="even"):
            resolve_min_pass(consensus="majority", min_pass=None, num_backends=4)

    def test_any_consensus(self) -> None:
        """'any' requires just 1 backend to pass."""
        assert resolve_min_pass(consensus="any", min_pass=None, num_backends=5) == 1

    def test_explicit_min_pass_overrides(self) -> None:
        """Explicit min_pass always takes precedence over consensus."""
        assert resolve_min_pass(consensus="all", min_pass=2, num_backends=5) == 2

    def test_explicit_min_pass_overrides_majority(self) -> None:
        """Explicit min_pass overrides even for majority."""
        assert resolve_min_pass(consensus="majority", min_pass=1, num_backends=3) == 1

    def test_unknown_consensus_raises(self) -> None:
        """Unknown consensus string raises ValueError."""
        with pytest.raises(ValueError, match="Unknown consensus"):
            resolve_min_pass(consensus="unknown", min_pass=None, num_backends=3)


class TestCheckConsensus:
    """Tests for check_consensus()."""

    def test_all_passed(self) -> None:
        """All results passing meets any threshold."""
        results = [
            VerificationResult(passed=True, reason="ok"),
            VerificationResult(passed=True, reason="ok"),
            VerificationResult(passed=True, reason="ok"),
        ]
        assert check_consensus(results, min_pass=3) is True

    def test_none_passed(self) -> None:
        """Zero passes fails any positive threshold."""
        results = [
            VerificationResult(passed=False, reason="fail"),
            VerificationResult(passed=False, reason="fail"),
        ]
        assert check_consensus(results, min_pass=1) is False

    def test_partial_meets_threshold(self) -> None:
        """2 of 3 passing meets threshold of 2."""
        results = [
            VerificationResult(passed=True, reason="ok"),
            VerificationResult(passed=False, reason="fail"),
            VerificationResult(passed=True, reason="ok"),
        ]
        assert check_consensus(results, min_pass=2) is True

    def test_partial_below_threshold(self) -> None:
        """1 of 3 passing does not meet threshold of 2."""
        results = [
            VerificationResult(passed=True, reason="ok"),
            VerificationResult(passed=False, reason="fail"),
            VerificationResult(passed=False, reason="fail"),
        ]
        assert check_consensus(results, min_pass=2) is False

    def test_empty_results_with_zero_threshold(self) -> None:
        """Empty results with 0 threshold passes (vacuous truth)."""
        assert check_consensus([], min_pass=0) is True

    def test_empty_results_with_positive_threshold(self) -> None:
        """Empty results with positive threshold fails."""
        assert check_consensus([], min_pass=1) is False
