"""Tests for ClaudeStreamProcessor Strategy (ADR-019)."""

from __future__ import annotations

import json

from ralph.adapters.backends.claude_stream import ClaudeStreamProcessor


class TestClaudeStreamProcessor:
    def test_process_line_text_delta_returns_text(self) -> None:
        proc = ClaudeStreamProcessor()
        line = json.dumps(
            {
                "type": "stream_event",
                "event": {
                    "type": "content_block_delta",
                    "index": 0,
                    "delta": {"type": "text_delta", "text": "Hello world"},
                },
            }
        )
        result = proc.process_line(line + "\n")
        assert result == "Hello world"

    def test_process_line_system_init_stores_model(self) -> None:
        proc = ClaudeStreamProcessor()
        line = json.dumps(
            {
                "type": "system",
                "subtype": "init",
                "model": "claude-sonnet-4-5",
                "session_id": "s1",
                "tools": ["Read", "Edit"],
            }
        )
        result = proc.process_line(line + "\n")
        assert result == ""

    def test_process_line_assistant_accumulates_tokens(self) -> None:
        proc = ClaudeStreamProcessor()
        line = json.dumps(
            {
                "type": "assistant",
                "message": {
                    "content": [{"type": "text", "text": "Done"}],
                    "usage": {"input_tokens": 100, "output_tokens": 50},
                },
            }
        )
        result = proc.process_line(line + "\n")
        # No TextDelta events seen → fallback returns text_content
        assert result == "Done\n"

    def test_process_line_assistant_empty_when_deltas_seen(self) -> None:
        """AssistantMessage returns empty if TextDelta events already displayed the text."""
        proc = ClaudeStreamProcessor()
        # First: a TextDelta event (simulates streaming)
        delta_line = json.dumps(
            {"type": "stream_event", "event": {"delta": {"type": "text_delta", "text": "Done"}}}
        )
        proc.process_line(delta_line + "\n")
        # Then: the AssistantMessage (complete text)
        msg_line = json.dumps(
            {
                "type": "assistant",
                "message": {
                    "content": [{"type": "text", "text": "Done"}],
                    "usage": {"input_tokens": 100, "output_tokens": 50},
                },
            }
        )
        result = proc.process_line(msg_line + "\n")
        assert result == ""  # Already displayed via TextDelta

    def test_process_line_result_builds_metadata(self) -> None:
        proc = ClaudeStreamProcessor()
        # Feed init first
        proc.process_line(
            json.dumps(
                {
                    "type": "system",
                    "subtype": "init",
                    "model": "test-model",
                    "tools": ["Read"],
                    "session_id": "s1",
                }
            )
            + "\n"
        )
        # Feed assistant
        proc.process_line(
            json.dumps(
                {
                    "type": "assistant",
                    "message": {
                        "content": [{"type": "text", "text": "ok"}],
                        "usage": {"input_tokens": 100, "output_tokens": 50},
                    },
                }
            )
            + "\n"
        )
        # Feed result
        result = proc.process_line(
            json.dumps(
                {
                    "type": "result",
                    "subtype": "success",
                    "cost_usd": 0.05,
                    "duration_ms": 5000,
                    "num_turns": 3,
                }
            )
            + "\n"
        )
        assert result == ""
        assert proc.execution_metadata is not None
        assert proc.execution_metadata.model == "test-model"
        assert proc.execution_metadata.cost_usd == 0.05

    def test_process_line_malformed_json_returns_raw(self) -> None:
        proc = ClaudeStreamProcessor()
        result = proc.process_line("not json at all\n")
        assert result == "not json at all\n"

    def test_extra_flags(self) -> None:
        proc = ClaudeStreamProcessor()
        assert proc.extra_flags() == ("--output-format", "stream-json", "--verbose")

    def test_reset_clears_state(self) -> None:
        proc = ClaudeStreamProcessor()
        proc.process_line(
            json.dumps(
                {
                    "type": "system",
                    "subtype": "init",
                    "model": "m1",
                    "tools": [],
                    "session_id": "s1",
                }
            )
            + "\n"
        )
        proc.process_line(
            json.dumps(
                {
                    "type": "result",
                    "subtype": "success",
                    "cost_usd": 0.01,
                    "duration_ms": 100,
                    "num_turns": 1,
                }
            )
            + "\n"
        )
        assert proc.execution_metadata is not None

        proc.reset()
        assert proc.execution_metadata is None

    def test_execution_metadata_none_before_result(self) -> None:
        proc = ClaudeStreamProcessor()
        assert proc.execution_metadata is None

    def test_execution_metadata_populated_after_result(self) -> None:
        proc = ClaudeStreamProcessor()
        proc.process_line(
            json.dumps(
                {
                    "type": "system",
                    "subtype": "init",
                    "model": "mock",
                    "tools": ["Bash"],
                    "session_id": "s1",
                }
            )
            + "\n"
        )
        proc.process_line(
            json.dumps(
                {
                    "type": "assistant",
                    "message": {
                        "content": [{"type": "text", "text": "hi"}],
                        "usage": {"input_tokens": 200, "output_tokens": 80},
                    },
                }
            )
            + "\n"
        )
        proc.process_line(
            json.dumps(
                {
                    "type": "result",
                    "subtype": "success",
                    "cost_usd": 0.03,
                    "duration_ms": 3000,
                    "num_turns": 2,
                }
            )
            + "\n"
        )
        meta = proc.execution_metadata
        assert meta is not None
        assert meta.model == "mock"
        assert meta.input_tokens == 200
        assert meta.output_tokens == 80
        assert meta.cost_usd == 0.03
        assert meta.duration_api_ms == 3000
        assert meta.num_turns == 2
        assert "Bash" in meta.tool_uses

    def test_full_sequence(self) -> None:
        """init -> deltas -> assistant -> result -> check metadata."""
        proc = ClaudeStreamProcessor()
        proc.reset()

        # Init
        r = proc.process_line(
            json.dumps(
                {
                    "type": "system",
                    "subtype": "init",
                    "model": "claude-sonnet-4-5",
                    "tools": ["Read", "Edit"],
                    "session_id": "sess-1",
                }
            )
            + "\n"
        )
        assert r == ""

        # Deltas
        r = proc.process_line(
            json.dumps(
                {
                    "type": "stream_event",
                    "event": {
                        "type": "content_block_delta",
                        "index": 0,
                        "delta": {"type": "text_delta", "text": "Hello "},
                    },
                }
            )
            + "\n"
        )
        assert r == "Hello "

        r = proc.process_line(
            json.dumps(
                {
                    "type": "stream_event",
                    "event": {
                        "type": "content_block_delta",
                        "index": 0,
                        "delta": {"type": "text_delta", "text": "world!"},
                    },
                }
            )
            + "\n"
        )
        assert r == "world!"

        # Assistant message
        r = proc.process_line(
            json.dumps(
                {
                    "type": "assistant",
                    "message": {
                        "content": [
                            {"type": "text", "text": "Hello world!"},
                            {"type": "tool_use", "name": "Read", "input": {}},
                        ],
                        "usage": {"input_tokens": 200, "output_tokens": 100},
                    },
                }
            )
            + "\n"
        )
        assert r == ""

        # Result
        r = proc.process_line(
            json.dumps(
                {
                    "type": "result",
                    "subtype": "success",
                    "cost_usd": 0.03,
                    "duration_ms": 3000,
                    "num_turns": 2,
                }
            )
            + "\n"
        )
        assert r == ""

        # Check metadata
        meta = proc.execution_metadata
        assert meta is not None
        assert meta.model == "claude-sonnet-4-5"
        assert meta.input_tokens == 200
        assert meta.output_tokens == 100
        assert meta.cost_usd == 0.03
        assert meta.duration_api_ms == 3000
        assert meta.num_turns == 2
        assert "Read" in meta.tool_uses
        assert "Edit" in meta.tool_uses

    def test_tool_uses_deduplicated(self) -> None:
        """Tool uses from init and assistant should be deduplicated."""
        proc = ClaudeStreamProcessor()
        proc.process_line(
            json.dumps(
                {
                    "type": "system",
                    "subtype": "init",
                    "model": "m",
                    "tools": ["Read", "Edit"],
                    "session_id": "s",
                }
            )
            + "\n"
        )
        proc.process_line(
            json.dumps(
                {
                    "type": "assistant",
                    "message": {
                        "content": [{"type": "tool_use", "name": "Read", "input": {}}],
                        "usage": {"input_tokens": 10, "output_tokens": 5},
                    },
                }
            )
            + "\n"
        )
        proc.process_line(
            json.dumps(
                {
                    "type": "result",
                    "subtype": "success",
                    "cost_usd": 0.01,
                    "duration_ms": 100,
                    "num_turns": 1,
                }
            )
            + "\n"
        )
        meta = proc.execution_metadata
        assert meta is not None
        # "Read" should appear only once
        assert meta.tool_uses.count("Read") == 1
