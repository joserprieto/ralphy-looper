"""Integration tests — Stream-JSON backend processing."""

from __future__ import annotations

import json
from pathlib import Path

from ralph.adapters.backends.claude_stream import (
    ClaudeStreamProcessor,
    TextDeltaEvent,
    parse_stream_line,
)
from ralph.adapters.backends.subprocess import SubprocessBackend
from ralph.ports.execution import ExecutionMetadata


class TestStreamJsonIntegration:
    def test_claude_backend_text_mode_backward_compat(self, tmp_path: Path) -> None:
        """SubprocessBackend without processor ignores stream-json parsing."""
        backend = SubprocessBackend(
            name="claude",
            command="claude",
            flags=("-p", "--dangerously-skip-permissions"),
            prompt_mode="file",
        )
        prompt = tmp_path / "prompt.md"
        prompt.write_text("test")
        cmd = backend.build_command(prompt)
        assert "--output-format" not in cmd
        assert "--verbose" not in cmd

    def test_process_output_line_with_real_json(self) -> None:
        """Process a realistic sequence of stream-json lines."""
        proc = ClaudeStreamProcessor()

        # System init
        init = json.dumps(
            {
                "type": "system",
                "subtype": "init",
                "model": "claude-sonnet-4-5",
                "tools": ["Read", "Edit", "Bash"],
                "session_id": "sess-123",
            }
        )
        result = proc.process_line(init + "\n")
        assert result == ""

        # Text deltas
        delta1 = json.dumps(
            {
                "type": "stream_event",
                "event": {
                    "type": "content_block_delta",
                    "index": 0,
                    "delta": {"type": "text_delta", "text": "Hello "},
                },
            }
        )
        result = proc.process_line(delta1 + "\n")
        assert result == "Hello "

        delta2 = json.dumps(
            {
                "type": "stream_event",
                "event": {
                    "type": "content_block_delta",
                    "index": 0,
                    "delta": {"type": "text_delta", "text": "world!"},
                },
            }
        )
        result = proc.process_line(delta2 + "\n")
        assert result == "world!"

        # Assistant message
        assistant = json.dumps(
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
        result = proc.process_line(assistant + "\n")
        assert result == ""

        # Result
        result_line = json.dumps(
            {
                "type": "result",
                "subtype": "success",
                "cost_usd": 0.03,
                "duration_ms": 3000,
                "num_turns": 2,
            }
        )
        result = proc.process_line(result_line + "\n")
        assert result == ""

        # Verify aggregated metadata
        metadata = proc.execution_metadata
        assert metadata is not None
        assert metadata.model == "claude-sonnet-4-5"
        assert metadata.input_tokens == 200
        assert metadata.output_tokens == 100
        assert metadata.cost_usd == 0.03
        assert metadata.duration_api_ms == 3000
        assert metadata.num_turns == 2
        assert "Read" in metadata.tool_uses

    def test_execution_metadata_from_mock_events(self) -> None:
        """Build ExecutionMetadata from a mock event sequence."""
        metadata = ExecutionMetadata(
            model="claude-sonnet-4-5",
            input_tokens=500,
            output_tokens=200,
            cost_usd=0.10,
            duration_api_ms=8000,
            num_turns=5,
            tool_uses=("Read", "Edit", "Bash"),
        )
        assert metadata.model == "claude-sonnet-4-5"
        assert metadata.input_tokens == 500
        assert metadata.output_tokens == 200
        assert metadata.cost_usd == 0.10
        assert metadata.duration_api_ms == 8000
        assert metadata.num_turns == 5
        assert len(metadata.tool_uses) == 3

    def test_parse_stream_line_roundtrip(self) -> None:
        """parse_stream_line correctly identifies TextDeltaEvent."""
        line = json.dumps(
            {
                "type": "stream_event",
                "event": {
                    "type": "content_block_delta",
                    "index": 0,
                    "delta": {"type": "text_delta", "text": "test text"},
                },
            }
        )
        event = parse_stream_line(line)
        assert isinstance(event, TextDeltaEvent)
        assert event.text == "test text"
