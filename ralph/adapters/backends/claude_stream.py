"""
Claude stream processor — Strategy for Claude CLI stream-json output.

Contains stream event types (Claude-specific NDJSON protocol detail)
and a processor class that converts raw stream lines into display text
while accumulating execution metadata.

ADR-019: Strategy pattern replaces Template Method _process_output_line().
ADR-020: Event types belong in adapter layer, not ports.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from ralph.ports.execution import ExecutionMetadata


@dataclass(frozen=True)
class StreamEvent:
    """Base event from stream-json output."""

    event_type: str
    raw: dict[str, Any]


@dataclass(frozen=True)
class SystemInitEvent(StreamEvent):
    """System initialization event with model and session info."""

    model: str = ""
    session_id: str = ""
    tools: tuple[str, ...] = ()


@dataclass(frozen=True)
class TextDeltaEvent(StreamEvent):
    """Text delta from streaming content block."""

    text: str = ""


@dataclass(frozen=True)
class AssistantMessageEvent(StreamEvent):
    """Complete assistant message with content and usage."""

    text_content: str = ""
    tool_uses: tuple[str, ...] = ()
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass(frozen=True)
class ResultEvent(StreamEvent):
    """Final result event with cost and duration."""

    cost_usd: float | None = None
    duration_ms: int | None = None
    num_turns: int | None = None
    is_error: bool = False


def parse_stream_line(line: str) -> StreamEvent | None:
    """Parse NDJSON line into typed StreamEvent. None if unparseable."""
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

    if event_type == "system" and data.get("subtype") == "init":
        return _parse_system_init(data)

    if event_type == "stream_event":
        return _parse_stream_event(data)

    if event_type == "assistant":
        return _parse_assistant(data)

    if event_type == "result":
        return _parse_result(data)

    return StreamEvent(event_type=event_type, raw=data)


def _parse_system_init(data: dict[str, Any]) -> SystemInitEvent:
    """Parse a system init event."""
    tools_raw = data.get("tools", [])
    tools = tuple(tools_raw) if isinstance(tools_raw, list) else ()
    return SystemInitEvent(
        event_type="system",
        raw=data,
        model=data.get("model", ""),
        session_id=data.get("session_id", ""),
        tools=tools,
    )


def _parse_stream_event(data: dict[str, Any]) -> TextDeltaEvent | StreamEvent:
    """Parse a stream_event — returns TextDeltaEvent for text deltas."""
    event = data.get("event", {})
    delta = event.get("delta", {}) if isinstance(event, dict) else {}
    delta_type = delta.get("type", "") if isinstance(delta, dict) else ""

    if delta_type == "text_delta":
        return TextDeltaEvent(
            event_type="stream_event",
            raw=data,
            text=delta.get("text", ""),
        )

    return StreamEvent(event_type="stream_event", raw=data)


def _parse_assistant(data: dict[str, Any]) -> AssistantMessageEvent:
    """Parse an assistant message event."""
    message = data.get("message", {})
    if not isinstance(message, dict):
        message = {}

    content_blocks = message.get("content", [])
    if not isinstance(content_blocks, list):
        content_blocks = []

    text_parts: list[str] = []
    tool_names: list[str] = []
    for block in content_blocks:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text":
            text_parts.append(block.get("text", ""))
        elif block.get("type") == "tool_use":
            name = block.get("name", "")
            if name:
                tool_names.append(name)

    usage = message.get("usage", {})
    if not isinstance(usage, dict):
        usage = {}

    return AssistantMessageEvent(
        event_type="assistant",
        raw=data,
        text_content="\n".join(text_parts),
        tool_uses=tuple(tool_names),
        input_tokens=usage.get("input_tokens", 0),
        output_tokens=usage.get("output_tokens", 0),
    )


def _parse_result(data: dict[str, Any]) -> ResultEvent:
    """Parse a result event."""
    subtype = data.get("subtype", "")
    return ResultEvent(
        event_type="result",
        raw=data,
        cost_usd=data.get("cost_usd"),
        duration_ms=data.get("duration_ms"),
        num_turns=data.get("num_turns"),
        is_error=subtype != "success",
    )


class ClaudeStreamProcessor:
    """
    Strategy for processing Claude CLI stream-json output lines.

    Converts NDJSON lines into display text (for TextDelta events)
    or empty strings (for metadata-only events), while accumulating
    execution metadata from the stream.
    """

    def __init__(self) -> None:
        self._events: list[StreamEvent] = []
        self._execution_metadata: ExecutionMetadata | None = None
        self._model: str | None = None
        self._total_input_tokens: int = 0
        self._total_output_tokens: int = 0
        self._tool_uses: list[str] = []
        self._turn_has_text_deltas: bool = False

    @property
    def execution_metadata(self) -> ExecutionMetadata | None:
        """Return metadata from the last stream-json execution."""
        return self._execution_metadata

    def extra_flags(self) -> tuple[str, ...]:
        """Return extra CLI flags needed for stream-json mode."""
        return ("--output-format", "stream-json", "--verbose")

    def reset(self) -> None:
        """Reset state for a new execution."""
        self._events = []
        self._execution_metadata = None
        self._model = None
        self._total_input_tokens = 0
        self._total_output_tokens = 0
        self._tool_uses = []
        self._turn_has_text_deltas = False

    def process_line(self, raw_line: str) -> str:
        """Process a raw output line with stream-json parsing.

        Returns text to accumulate/display. Empty string = skip.
        Falls back to returning the raw line if JSON is malformed.
        """
        event = parse_stream_line(raw_line)
        if event is None:
            return raw_line  # Fallback: treat as plain text

        self._events.append(event)

        if isinstance(event, TextDeltaEvent):
            if event.text:
                self._turn_has_text_deltas = True
            return event.text

        if isinstance(event, SystemInitEvent):
            self._model = event.model
            self._tool_uses.extend(event.tools)
            return ""

        if isinstance(event, AssistantMessageEvent):
            self._total_input_tokens += event.input_tokens
            self._total_output_tokens += event.output_tokens
            self._tool_uses.extend(event.tool_uses)
            # Fallback: if no TextDelta events were seen for this turn,
            # return the complete text from the AssistantMessage.
            # This handles CLI versions that don't emit streaming deltas.
            text = ""
            if not self._turn_has_text_deltas and event.text_content:
                text = event.text_content + "\n"
            self._turn_has_text_deltas = False  # Reset for next turn
            return text

        if isinstance(event, ResultEvent):
            self._execution_metadata = ExecutionMetadata(
                model=self._model,
                input_tokens=self._total_input_tokens,
                output_tokens=self._total_output_tokens,
                cost_usd=event.cost_usd,
                duration_api_ms=event.duration_ms,
                num_turns=event.num_turns,
                tool_uses=tuple(dict.fromkeys(self._tool_uses)),
            )
            return ""

        return ""  # Other event types
