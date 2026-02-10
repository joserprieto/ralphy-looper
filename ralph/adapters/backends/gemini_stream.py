"""
Gemini stream processor — Strategy for Gemini CLI stream-json output.

Contains stream event types (Gemini-specific protocol detail)
and a processor class that converts raw stream lines into display text
while accumulating execution metadata.

N=2: Extracting StreamProcessor port (ADR-019).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from ralph.ports.execution import ExecutionMetadata


@dataclass(frozen=True)
class GeminiStreamEvent:
    """Base event from Gemini stream-json output."""

    type: str
    raw: dict[str, Any]


@dataclass(frozen=True)
class GeminiInitEvent(GeminiStreamEvent):
    """Gemini initialization event."""

    model: str = ""


@dataclass(frozen=True)
class GeminiTextEvent(GeminiStreamEvent):
    """Text chunk from Gemini."""

    text: str = ""


@dataclass(frozen=True)
class GeminiUsageEvent(GeminiStreamEvent):
    """Usage information from Gemini."""

    input_tokens: int = 0
    output_tokens: int = 0


@dataclass(frozen=True)
class GeminiCompleteEvent(GeminiStreamEvent):
    """Final completion event."""

    status: str = "success"


def parse_gemini_line(line: str) -> GeminiStreamEvent | None:
    """Parse Gemini NDJSON line into typed GeminiStreamEvent."""
    stripped = line.strip()
    if not stripped:
        return None

    try:
        data = json.loads(stripped)
    except json.JSONDecodeError:
        return None

    if not isinstance(data, dict) or "type" not in data:
        return None

    event_type: str = data["type"]

    if event_type == "init":
        return GeminiInitEvent(type="init", raw=data, model=data.get("model", ""))

    if event_type == "text":
        return GeminiTextEvent(type="text", raw=data, text=data.get("text", ""))

    if event_type == "usage":
        return GeminiUsageEvent(
            type="usage",
            raw=data,
            input_tokens=data.get("input_tokens", 0),
            output_tokens=data.get("output_tokens", 0),
        )

    if event_type == "complete":
        return GeminiCompleteEvent(type="complete", raw=data, status=data.get("status", "success"))

    return GeminiStreamEvent(type=event_type, raw=data)


class GeminiStreamProcessor:
    """
    Strategy for processing Gemini CLI stream-json output lines.
    """

    def __init__(self) -> None:
        self._execution_metadata: ExecutionMetadata | None = None
        self._model: str | None = None
        self._input_tokens: int = 0
        self._output_tokens: int = 0

    @property
    def execution_metadata(self) -> ExecutionMetadata | None:
        """Return metadata from the last execution."""
        return self._execution_metadata

    def extra_flags(self) -> tuple[str, ...]:
        """Return extra CLI flags for Gemini stream-json."""
        return ("--output-format", "stream-json")

    def reset(self) -> None:
        """Reset state."""
        self._execution_metadata = None
        self._model = None
        self._input_tokens = 0
        self._output_tokens = 0

    def process_line(self, raw_line: str) -> str:
        """Process a raw line from Gemini."""
        event = parse_gemini_line(raw_line)
        if event is None:
            return raw_line

        if isinstance(event, GeminiInitEvent):
            self._model = event.model
            return ""

        if isinstance(event, GeminiTextEvent):
            return event.text

        if isinstance(event, GeminiUsageEvent):
            self._input_tokens = event.input_tokens
            self._output_tokens = event.output_tokens
            return ""

        if isinstance(event, GeminiCompleteEvent):
            self._execution_metadata = ExecutionMetadata(
                model=self._model,
                input_tokens=self._input_tokens,
                output_tokens=self._output_tokens,
            )
            return ""

        return ""
