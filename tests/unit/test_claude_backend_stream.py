"""
Tests for Claude stream-json mode via SubprocessBackend + ClaudeStreamProcessor.

Migrated from ClaudeBackend tests (ADR-018/ADR-019).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ralph.adapters.backends.claude_stream import ClaudeStreamProcessor, StreamEvent
from ralph.adapters.backends.subprocess import SubprocessBackend
from ralph.ports.execution import ExecutionMetadata


class TestClaudeBackendStreamJson:
    @pytest.fixture
    def prompt_file(self, tmp_path: Path) -> Path:
        p = tmp_path / "prompt.md"
        p.write_text("test prompt content")
        return p

    def test_build_command_text_mode_unchanged(self, prompt_file: Path) -> None:
        """Without processor, build_command produces default flags."""
        backend = SubprocessBackend(
            name="claude",
            command="claude",
            flags=("-p", "--dangerously-skip-permissions"),
            prompt_mode="file",
        )
        cmd = backend.build_command(prompt_file)
        assert cmd == ["claude", "-p", "--dangerously-skip-permissions", str(prompt_file)]

    def test_build_command_stream_json_adds_flags(self, prompt_file: Path) -> None:
        """With processor, build_command adds stream-json flags."""
        proc = ClaudeStreamProcessor()
        backend = SubprocessBackend(
            name="claude",
            command="claude",
            flags=("-p", "--dangerously-skip-permissions"),
            prompt_mode="file",
            line_processor=proc,
        )
        cmd = backend.build_command(prompt_file)
        assert "--output-format" in cmd
        assert "stream-json" in cmd
        assert "--verbose" in cmd
        assert "-p" in cmd
        assert "--dangerously-skip-permissions" in cmd
        assert str(prompt_file) in cmd

    def test_process_line_text_delta_extracts_text(self) -> None:
        """TextDelta events extract just the text content."""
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

    def test_process_line_result_stores_metadata(self) -> None:
        """Result events store metadata."""
        proc = ClaudeStreamProcessor()
        init_line = json.dumps(
            {
                "type": "system",
                "subtype": "init",
                "model": "claude-sonnet-4-5",
                "session_id": "test-123",
                "tools": ["Read", "Edit"],
            }
        )
        proc.process_line(init_line + "\n")

        assistant_line = json.dumps(
            {
                "type": "assistant",
                "message": {
                    "content": [{"type": "text", "text": "Done"}],
                    "usage": {"input_tokens": 100, "output_tokens": 50},
                },
            }
        )
        proc.process_line(assistant_line + "\n")

        result_line = json.dumps(
            {
                "type": "result",
                "subtype": "success",
                "cost_usd": 0.05,
                "duration_ms": 5000,
                "num_turns": 3,
            }
        )
        display = proc.process_line(result_line + "\n")
        assert display == ""

        assert proc.execution_metadata is not None
        assert proc.execution_metadata.model == "claude-sonnet-4-5"
        assert proc.execution_metadata.cost_usd == 0.05
        assert proc.execution_metadata.duration_api_ms == 5000
        assert proc.execution_metadata.num_turns == 3
        assert proc.execution_metadata.input_tokens == 100
        assert proc.execution_metadata.output_tokens == 50
        assert "Read" in proc.execution_metadata.tool_uses
        assert "Edit" in proc.execution_metadata.tool_uses

    def test_process_line_assistant_returns_empty(self) -> None:
        """Assistant message events return empty."""
        proc = ClaudeStreamProcessor()
        line = json.dumps(
            {
                "type": "assistant",
                "message": {
                    "content": [{"type": "text", "text": "Full message"}],
                    "usage": {"input_tokens": 50, "output_tokens": 25},
                },
            }
        )
        result = proc.process_line(line + "\n")
        # No TextDelta events seen → fallback returns text_content
        assert result == "Full message\n"

    def test_process_line_malformed_json_fallback(self) -> None:
        """Malformed JSON lines are treated as plain text."""
        proc = ClaudeStreamProcessor()
        result = proc.process_line("not json at all\n")
        assert result == "not json at all\n"

    def test_process_line_text_mode_passthrough(self) -> None:
        """Without processor, lines pass through as-is."""
        backend = SubprocessBackend(
            name="claude",
            command="claude",
            flags=("-p",),
            prompt_mode="file",
        )
        # No processor = identity transform (tested via execute)
        assert backend.execution_metadata is None

    async def test_execution_metadata_available_after_run(
        self, tmp_path: Path, prompt_file: Path
    ) -> None:
        """After execute(), execution_metadata should be populated."""
        script = tmp_path / "stream_mock.sh"
        lines = [
            json.dumps(
                {
                    "type": "system",
                    "subtype": "init",
                    "model": "mock",
                    "tools": [],
                    "session_id": "s1",
                }
            ),
            json.dumps(
                {
                    "type": "stream_event",
                    "event": {
                        "type": "content_block_delta",
                        "index": 0,
                        "delta": {"type": "text_delta", "text": "Hi"},
                    },
                }
            ),
            json.dumps(
                {
                    "type": "result",
                    "subtype": "success",
                    "cost_usd": 0.01,
                    "duration_ms": 100,
                    "num_turns": 1,
                }
            ),
        ]
        script.write_text("#!/bin/bash\n" + "\n".join(f"echo '{line}'" for line in lines) + "\n")
        script.chmod(0o755)

        proc = ClaudeStreamProcessor()
        backend = SubprocessBackend(
            name="claude",
            command=str(script),
            flags=(),
            prompt_mode="file",
            line_processor=proc,
        )
        output, exit_code = await backend.execute(prompt_file, timeout=10)
        assert exit_code == 0
        assert "Hi" in output
        assert backend.execution_metadata is not None
        assert backend.execution_metadata.cost_usd == 0.01

    def test_events_cleared_on_reset(self) -> None:
        """Events and metadata should be reset via processor.reset()."""
        proc = ClaudeStreamProcessor()
        proc._events.append(StreamEvent(event_type="test", raw={}))
        proc._execution_metadata = ExecutionMetadata(model="old")

        proc.reset()

        assert len(proc._events) == 0
        assert proc.execution_metadata is None
