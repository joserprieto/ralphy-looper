"""
Execution metadata — Domain value object for backend execution results.

Captures aggregated metadata from a backend execution (tokens, cost,
duration, tool usage). Protocol-agnostic; populated by stream processors.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ExecutionMetadata:
    """Aggregated metadata from a backend execution."""

    model: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float | None = None
    duration_api_ms: int | None = None
    num_turns: int | None = None
    tool_uses: tuple[str, ...] = ()
