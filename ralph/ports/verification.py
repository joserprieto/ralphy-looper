"""
Verification port — Contract for phase verification agents.

Defines the protocol for verifiers that can validate phase output,
and the immutable result type they return.
"""

from __future__ import annotations

from collections.abc import Sequence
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


def build_feedback_content(
    original_prompt: str,
    failed_results: Sequence[VerificationResult],
) -> str:
    """Build feedback markdown from failing verification results."""
    # Filter to only failed results
    failures = [r for r in failed_results if not r.passed]

    if not failures:
        return original_prompt

    feedback_lines: list[str] = []
    for r in failures:
        feedback_lines.append(f"### Verifier: {r.verifier_name}")
        feedback_lines.append(f"**Reason:** {r.reason}")
        if r.details:
            feedback_lines.append("**Details:**")
            for d in r.details:
                feedback_lines.append(f"- {d}")
        feedback_lines.append("")

    feedback_section = "\n".join(feedback_lines)
    return f"""{original_prompt}

---

## VERIFICATION FEEDBACK

The previous attempt did not pass verification. Please address the following issues:

{feedback_section}
"""
