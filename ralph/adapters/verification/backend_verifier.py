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

    def __init__(
        self, backend: BackendPort, *, timeout: int = 600, work_dir: Path | None = None
    ) -> None:
        self._backend = backend
        self._timeout = timeout
        self._work_dir = work_dir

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

        # Write prompt to project dir (non-blocking I/O)
        tmp_file: Path | None = None
        try:
            tmp_file = await asyncio.to_thread(self._write_prompt_file, prompt_text, phase.id)
            backend_output, exit_code = await self._backend.execute(tmp_file, self._timeout)
            result = self._parse_result(backend_output, exit_code=exit_code)
            return VerificationResult(
                passed=result.passed,
                reason=result.reason,
                details=result.details,
                verifier_name=self.name,
            )
        finally:
            # Only delete temp files, not work_dir verification prompts (useful for debugging)
            if tmp_file is not None and self._work_dir is None:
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

        # Truncate output to avoid overwhelming the verifier
        max_output = 4000
        truncated_output = output[:max_output]
        if len(output) > max_output:
            truncated_output += "\n... (output truncated)"

        return f"""You are a VERIFICATION AGENT reviewing whether a coding task was completed.

IMPORTANT: You are NOT the executor. Do NOT create files, run commands, or write code.
Your ONLY job is to READ the information below and output ONE line of JSON.

## What was requested (requirements summary)

The execution agent was asked to complete phase "{phase.id}" ({phase.name or "unnamed"}).
The original requirements are quoted below for reference — DO NOT EXECUTE THEM:

<requirements>
{base_prompt}
</requirements>

## What the execution agent produced

<execution_output>
{truncated_output}
</execution_output>

## Your verdict

Based on the execution output, did the agent fulfill the requirements?
Respond with ONLY this single line (no other text, no explanation, no code blocks):

VERIFICATION_RESULT:{{"passed": true, "reason": "brief summary", "details": []}}

or

VERIFICATION_RESULT:{{"passed": false, "reason": "what is missing", "details": ["issue1"]}}
"""

    def _write_prompt_file(self, text: str, phase_id: str) -> Path:
        """Write prompt text to a file and return its path."""
        if self._work_dir is not None:
            verify_dir = self._work_dir / "verification"
            verify_dir.mkdir(parents=True, exist_ok=True)
            p = verify_dir / f"verify-{phase_id}-{self._backend.name}.md"
            p.write_text(text)
            return p

        # Fallback to temp file if no work_dir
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

        # Strategy 1: Search for the marker on a line (exact match)
        for line in output.splitlines():
            stripped = line.strip().strip("`")  # Strip code-block backticks
            if stripped.startswith(_MARKER):
                json_str = stripped[len(_MARKER) :]
                result = self._try_parse_json(json_str)
                if result is not None:
                    return result

                # If we found the marker but couldn't parse it, report parse error
                # instead of falling through to Strategy 2/3 or "not found".
                return VerificationResult(
                    passed=False,
                    reason=f"Could not parse verification result JSON: {json_str[:100]}",
                    verifier_name=self.name,
                )

        # Strategy 2: Search for marker anywhere in the output (embedded in text)
        marker_pos = output.find(_MARKER)
        if marker_pos >= 0:
            rest = output[marker_pos + len(_MARKER) :]
            # Extract until end of line or end of JSON
            eol = rest.find("\n")
            json_str = rest[:eol] if eol >= 0 else rest
            result = self._try_parse_json(json_str.strip().strip("`"))
            if result is not None:
                return result

        # Strategy 3: Look for JSON with "passed" key anywhere in output
        import re

        json_pattern = re.compile(r'\{[^{}]*"passed"\s*:\s*(true|false)[^{}]*\}', re.IGNORECASE)
        match = json_pattern.search(output)
        if match:
            result = self._try_parse_json(match.group(0))
            if result is not None:
                return result

        return VerificationResult(
            passed=False,
            reason=f"No VERIFICATION_RESULT marker found in verifier output (output length: {len(output)} chars)",
        )

    @staticmethod
    def _try_parse_json(json_str: str) -> VerificationResult | None:
        """Try to parse a JSON string into a VerificationResult."""
        try:
            data = json.loads(json_str)
            return VerificationResult(
                passed=bool(data.get("passed", False)),
                reason=str(data.get("reason", "")),
                details=list(data.get("details", [])),
            )
        except (json.JSONDecodeError, TypeError, AttributeError):
            return None
