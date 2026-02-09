"""
Consensus logic — Pure functions for verification consensus resolution.

Determines how many verifiers must pass based on the consensus strategy,
and checks whether a set of results meets the threshold.
"""

from __future__ import annotations

from ralph.ports.verification import VerificationResult


def resolve_min_pass(
    *,
    consensus: str,
    min_pass: int | None,
    num_backends: int,
) -> int:
    """
    Resolve the minimum number of passing verifiers required.

    Args:
        consensus: Strategy name ('all', 'majority', 'any').
        min_pass: Explicit override. If set, takes precedence.
        num_backends: Total number of verification backends.

    Returns:
        Minimum number of passes required.

    Raises:
        ValueError: If consensus is 'majority' with even num_backends,
                    or if consensus is unknown.
    """
    if min_pass is not None:
        return min_pass

    if consensus == "all":
        return num_backends
    if consensus == "majority":
        if num_backends % 2 == 0:
            msg = (
                f"'majority' consensus requires an odd number of backends, "
                f"got even ({num_backends})"
            )
            raise ValueError(msg)
        return (num_backends // 2) + 1
    if consensus == "any":
        return 1

    msg = f"Unknown consensus strategy: {consensus!r}. Must be 'all', 'majority', or 'any'."
    raise ValueError(msg)


def check_consensus(results: list[VerificationResult], min_pass: int) -> bool:
    """
    Check whether verification results meet the consensus threshold.

    Args:
        results: List of verification results from all verifiers.
        min_pass: Minimum number of passing results required.

    Returns:
        True if the number of passed results >= min_pass.
    """
    passed_count = sum(1 for r in results if r.passed)
    return passed_count >= min_pass
