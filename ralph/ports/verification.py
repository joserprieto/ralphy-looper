"""
Verification port — Contract for phase verification agents.

Defines the protocol for verifiers that can validate phase output,
and the immutable result type they return.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from ralph.ports.config import PhaseConfig


@dataclass(frozen=True)
class VerificationResult:
    """
    Immutable result from a verification agent.

    Attributes:
        passed: Whether the verification passed.
        reason: Human-readable explanation of the result.
        details: Optional list of detail lines (e.g., per-check results).
        verifier_name: Name of the verifier that produced this result.
    """

    passed: bool
    reason: str
    details: list[str] = field(default_factory=list)
    verifier_name: str = ""


class VerificationPort(Protocol):
    """
    Contract for phase verification agents.

    Implementations verify the output of a phase execution
    and return a VerificationResult indicating pass/fail.
    """

    @property
    def name(self) -> str:
        """Return the verifier identifier."""
        ...

    async def verify(self, phase: PhaseConfig, output: str) -> VerificationResult:
        """
        Verify the output of a phase execution.

        Args:
            phase: The phase configuration that was executed.
            output: The combined output from the backend execution.

        Returns:
            VerificationResult with pass/fail and explanation.
        """
        ...
