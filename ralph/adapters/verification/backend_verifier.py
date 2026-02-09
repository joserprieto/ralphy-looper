"""
BackendVerifier — Adapter that composes a BackendPort into a VerificationPort.

Runs a verification prompt through an existing backend and parses
the output for a structured VERIFICATION_RESULT marker.
"""

from __future__ import annotations

import asyncio
import json
import tempfile
from pathlib import Path

from ralph.ports.backend import BackendPort
from ralph.ports.config import PhaseConfig
from ralph.ports.verification import VerificationResult

_MARKER = "VERIFICATION_RESULT:"


class BackendVerifier:
    """
    Verification adapter that delegates to a BackendPort.

    Composes (not inherits) a BackendPort to execute verification
    prompts and parse structured results.
    """

    def __init__(self, backend: BackendPort, *, timeout: int = 600) -> None:
        self._backend = backend
        self._timeout = timeout

    @property
    def name(self) -> str:
        """Return verifier identifier: 'verifier-{backend.name}'."""
        return f"verifier-{self._backend.name}"

    async def verify(self, phase: PhaseConfig, output: str) -> VerificationResult:
        """
        Verify the output of a phase execution.

        Builds a verification prompt, runs it through the backend,
        and parses the structured result.
        """
        prompt_text = self._build_prompt(phase, output)

        # Write prompt to temp file (non-blocking I/O)
        tmp_file: Path | None = None
        try:
            tmp_file = await asyncio.to_thread(self._write_temp_prompt, prompt_text)
            backend_output, exit_code = await self._backend.execute(tmp_file, self._timeout)
            result = self._parse_result(backend_output, exit_code=exit_code)
            return VerificationResult(
                passed=result.passed,
                reason=result.reason,
                details=result.details,
                verifier_name=self.name,
            )
        finally:
            if tmp_file is not None:
                await asyncio.to_thread(self._cleanup_temp, tmp_file)

    def _build_prompt(self, phase: PhaseConfig, output: str) -> str:
        """Build the verification prompt text."""
        # Use custom verification prompt if provided, else use phase prompt
        if phase.verification_prompt is not None and phase.verification_prompt.exists():
            base_prompt = phase.verification_prompt.read_text()
        elif phase.prompt.exists():
            base_prompt = phase.prompt.read_text()
        else:
            base_prompt = f"Phase: {phase.id}"

        return f"""{base_prompt}

---

## VERIFICATION TASK

Review the following output from the phase execution and determine if it
meets the requirements. Respond with a VERIFICATION_RESULT marker.

### Phase Output

```
{output}
```

### Instructions

Analyze the output above. Then output EXACTLY one line in this format:

VERIFICATION_RESULT:{{"passed": true/false, "reason": "explanation", "details": ["detail1", "detail2"]}}
"""

    @staticmethod
    def _write_temp_prompt(text: str) -> Path:
        """Write prompt text to a temp file and return its path."""
        fd, path = tempfile.mkstemp(suffix=".md", prefix="ralph-verify-")
        import os

        os.close(fd)
        p = Path(path)
        p.write_text(text)
        return p

    @staticmethod
    def _cleanup_temp(path: Path) -> None:
        """Remove temp file if it exists."""
        path.unlink(missing_ok=True)

    def _parse_result(self, output: str, *, exit_code: int) -> VerificationResult:
        """Parse backend output for VERIFICATION_RESULT marker."""
        # Negative exit code means backend error (timeout, not found, etc.)
        if exit_code < 0:
            return VerificationResult(
                passed=False,
                reason=f"Backend error (exit code {exit_code})",
            )

        # Search for the marker
        for line in output.splitlines():
            stripped = line.strip()
            if stripped.startswith(_MARKER):
                json_str = stripped[len(_MARKER) :]
                try:
                    data = json.loads(json_str)
                    return VerificationResult(
                        passed=bool(data.get("passed", False)),
                        reason=str(data.get("reason", "")),
                        details=list(data.get("details", [])),
                    )
                except (json.JSONDecodeError, TypeError, AttributeError):
                    return VerificationResult(
                        passed=False,
                        reason=f"Could not parse verification result JSON: {json_str[:200]}",
                    )

        return VerificationResult(
            passed=False,
            reason="No VERIFICATION_RESULT marker found in backend output",
        )
