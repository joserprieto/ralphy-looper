"""Tests for execution metadata in iteration logs."""

from __future__ import annotations

from ralph.ports.execution import ExecutionMetadata
from ralph.ports.logging import format_log_content


class TestLogMetadata:
    def test_format_without_metadata_unchanged(self) -> None:
        """format_log_content without metadata produces original format."""
        content = format_log_content(
            header="TEST HEADER",
            timestamp_iso="2025-01-01T00:00:00",
            phase_id="phase-01",
            iteration=1,
            backend_name="claude",
            command_str="claude -p prompt.md",
            output="Hello world",
            exit_code=0,
            duration=1.5,
            signals=[],
        )
        assert "EXECUTION METADATA" not in content
        assert "Hello world" in content

    def test_format_with_metadata_includes_section(self) -> None:
        """format_log_content with metadata includes [EXECUTION METADATA] section."""
        metadata = ExecutionMetadata(
            model="claude-sonnet-4-5",
            input_tokens=1234,
            output_tokens=567,
            cost_usd=0.05,
            duration_api_ms=5200,
            num_turns=3,
            tool_uses=("Read", "Edit", "Bash"),
        )
        content = format_log_content(
            header="TEST HEADER",
            timestamp_iso="2025-01-01T00:00:00",
            phase_id="phase-01",
            iteration=1,
            backend_name="claude",
            command_str="claude -p prompt.md",
            output="Hello world",
            exit_code=0,
            duration=1.5,
            signals=[],
            execution_metadata=metadata,
        )
        assert "[EXECUTION METADATA]" in content
        assert "claude-sonnet-4-5" in content
        assert "1234" in content
        assert "567" in content
        assert "$0.05" in content
        assert "5200" in content
        assert "3" in content
        assert "Read" in content
        assert "Edit" in content
        assert "Bash" in content

    def test_format_metadata_partial_fields(self) -> None:
        """Metadata with None fields still produces a valid section."""
        metadata = ExecutionMetadata(
            model=None,
            input_tokens=0,
            output_tokens=0,
            cost_usd=None,
            duration_api_ms=None,
            num_turns=None,
        )
        content = format_log_content(
            header="TEST HEADER",
            timestamp_iso="2025-01-01T00:00:00",
            phase_id="phase-01",
            iteration=1,
            backend_name="claude",
            command_str="claude -p prompt.md",
            output="Hello world",
            exit_code=0,
            duration=1.5,
            signals=[],
            execution_metadata=metadata,
        )
        assert "[EXECUTION METADATA]" in content
        assert "N/A" in content  # None fields should show N/A

    def test_format_metadata_tool_uses(self) -> None:
        """Tool uses are formatted as comma-separated list."""
        metadata = ExecutionMetadata(
            tool_uses=("Read", "Edit"),
        )
        content = format_log_content(
            header="TEST HEADER",
            timestamp_iso="2025-01-01T00:00:00",
            phase_id="phase-01",
            iteration=1,
            backend_name="claude",
            command_str="claude -p prompt.md",
            output="output",
            exit_code=0,
            duration=1.0,
            signals=[],
            execution_metadata=metadata,
        )
        assert "Read, Edit" in content
