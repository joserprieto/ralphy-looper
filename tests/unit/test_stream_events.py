"""
Tests for StreamEvent types and parse_stream_line() pure function.

TDD: These tests were written BEFORE the implementation.
"""

from __future__ import annotations

import json

import pytest

from ralph.adapters.backends.claude_stream import (
    AssistantMessageEvent,
    ResultEvent,
    StreamEvent,
    SystemInitEvent,
    TextDeltaEvent,
    parse_stream_line,
)
from ralph.ports.execution import ExecutionMetadata


class TestParseStreamLine:
    def test_parse_system_init(self) -> None:
        line = json.dumps(
            {
                "type": "system",
                "subtype": "init",
                "model": "claude-sonnet-4-5",
                "session_id": "abc",
                "tools": ["Read", "Edit"],
            }
        )
        event = parse_stream_line(line)

        assert isinstance(event, SystemInitEvent)
        assert event.model == "claude-sonnet-4-5"
        assert event.session_id == "abc"
        assert event.tools == ("Read", "Edit")
        assert event.event_type == "system"

    def test_parse_text_delta(self) -> None:
        line = json.dumps(
            {
                "type": "stream_event",
                "event": {
                    "type": "content_block_delta",
                    "index": 0,
                    "delta": {"type": "text_delta", "text": "Hello"},
                },
            }
        )
        event = parse_stream_line(line)

        assert isinstance(event, TextDeltaEvent)
        assert event.text == "Hello"
        assert event.event_type == "stream_event"

    def test_parse_assistant_text_only(self) -> None:
        line = json.dumps(
            {
                "type": "assistant",
                "message": {
                    "content": [{"type": "text", "text": "Full response"}],
                    "usage": {"input_tokens": 100, "output_tokens": 50},
                },
            }
        )
        event = parse_stream_line(line)

        assert isinstance(event, AssistantMessageEvent)
        assert event.text_content == "Full response"
        assert event.tool_uses == ()
        assert event.input_tokens == 100
        assert event.output_tokens == 50

    def test_parse_assistant_with_tools(self) -> None:
        line = json.dumps(
            {
                "type": "assistant",
                "message": {
                    "content": [
                        {"type": "text", "text": "Let me help."},
                        {"type": "tool_use", "name": "Read", "id": "t1"},
                        {"type": "tool_use", "name": "Edit", "id": "t2"},
                    ],
                    "usage": {"input_tokens": 200, "output_tokens": 80},
                },
            }
        )
        event = parse_stream_line(line)

        assert isinstance(event, AssistantMessageEvent)
        assert event.text_content == "Let me help."
        assert event.tool_uses == ("Read", "Edit")

    def test_parse_assistant_usage(self) -> None:
        line = json.dumps(
            {
                "type": "assistant",
                "message": {
                    "content": [{"type": "text", "text": "ok"}],
                    "usage": {"input_tokens": 500, "output_tokens": 250},
                },
            }
        )
        event = parse_stream_line(line)

        assert isinstance(event, AssistantMessageEvent)
        assert event.input_tokens == 500
        assert event.output_tokens == 250

    def test_parse_result_success(self) -> None:
        line = json.dumps(
            {
                "type": "result",
                "subtype": "success",
                "cost_usd": 0.05,
                "duration_ms": 5000,
                "num_turns": 3,
            }
        )
        event = parse_stream_line(line)

        assert isinstance(event, ResultEvent)
        assert event.cost_usd == 0.05
        assert event.duration_ms == 5000
        assert event.num_turns == 3
        assert event.is_error is False

    def test_parse_result_error(self) -> None:
        line = json.dumps(
            {
                "type": "result",
                "subtype": "error",
                "cost_usd": 0.01,
                "duration_ms": 1000,
                "num_turns": 1,
            }
        )
        event = parse_stream_line(line)

        assert isinstance(event, ResultEvent)
        assert event.is_error is True

    def test_parse_unknown_type(self) -> None:
        line = json.dumps({"type": "user", "data": "something"})
        event = parse_stream_line(line)

        assert isinstance(event, StreamEvent)
        assert not isinstance(event, SystemInitEvent)
        assert not isinstance(event, TextDeltaEvent)
        assert not isinstance(event, AssistantMessageEvent)
        assert not isinstance(event, ResultEvent)
        assert event.event_type == "user"
        assert event.raw == {"type": "user", "data": "something"}

    def test_parse_malformed_json(self) -> None:
        result = parse_stream_line("not json at all")

        assert result is None

    def test_parse_empty_line(self) -> None:
        result = parse_stream_line("")

        assert result is None

    def test_parse_plain_text(self) -> None:
        result = parse_stream_line("some plain output")

        assert result is None

    def test_all_events_frozen(self) -> None:
        """Verify all event classes are frozen dataclasses."""
        stream = StreamEvent(event_type="x", raw={})
        with pytest.raises(AttributeError):
            stream.event_type = "y"  # type: ignore[misc]

        init = SystemInitEvent(event_type="system", raw={})
        with pytest.raises(AttributeError):
            init.model = "changed"  # type: ignore[misc]

        delta = TextDeltaEvent(event_type="stream_event", raw={})
        with pytest.raises(AttributeError):
            delta.text = "changed"  # type: ignore[misc]

        assistant = AssistantMessageEvent(event_type="assistant", raw={})
        with pytest.raises(AttributeError):
            assistant.text_content = "changed"  # type: ignore[misc]

        result = ResultEvent(event_type="result", raw={})
        with pytest.raises(AttributeError):
            result.is_error = True  # type: ignore[misc]

        meta = ExecutionMetadata()
        with pytest.raises(AttributeError):
            meta.model = "changed"  # type: ignore[misc]
