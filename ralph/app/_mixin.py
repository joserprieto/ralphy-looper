"""
Orchestrator mixin — Shared orchestrator logic.

Extracts common methods used by the Orchestrator
(following _BackendMixin pattern).
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ralph.ports.config import OrchestratorConfig

_SIGNAL_LOOP: str = "LOOP_COMPLETE"
_SIGNAL_PHASE: str = "PHASE_COMPLETE"


class _OrchestratorMixin:
    """
    Shared orchestrator functionality.

    Provides:
    - _detect_signals(): Scan output for completion signals (word-boundary aware)
    - run_dry(): Validate configuration without executing
    - _format_log_content(): Build structured log file content
    """

    _config: OrchestratorConfig

    def _detect_signals(self, output: str) -> list[str]:
        """Scan output for completion signals using word boundaries."""
        signals: list[str] = []
        if re.search(rf"\b{re.escape(self._config.completion_signal)}\b", output):
            signals.append(_SIGNAL_LOOP)
        if re.search(rf"\b{re.escape(self._config.phase_completion_signal)}\b", output):
            signals.append(_SIGNAL_PHASE)
        return signals

    def run_dry(self) -> list[str]:
        """
        Validate configuration without executing.

        Returns:
            List of validation errors (empty if valid).
        """
        errors: list[str] = []
        for phase in self._config.phases:
            if not phase.prompt.exists():
                errors.append(f"Phase {phase.id}: Prompt file not found: {phase.prompt}")
        return errors

    def _format_log_content(
        self,
        *,
        header: str,
        timestamp_iso: str,
        phase_id: str,
        iteration: int,
        backend_name: str,
        command_str: str,
        output: str,
        exit_code: int,
        duration: float,
        signals: list[str],
    ) -> str:
        """Build structured log file content."""
        return f"""================================================================================
{header}
================================================================================
Timestamp:   {timestamp_iso}
Phase:       {phase_id}
Iteration:   {iteration}
Backend:     {backend_name}
Command:     {command_str}
================================================================================

[OUTPUT]
{output}

================================================================================
Exit Code:   {exit_code}
Duration:    {duration:.1f}s
Signals:     {", ".join(signals) if signals else "None"}
================================================================================
"""
