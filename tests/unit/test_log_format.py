"""
Tests for standalone format_log_content function.

TDD: Tests written BEFORE the implementation in ralph/ports/logging.py.
"""

from __future__ import annotations

from ralph.ports.logging import format_log_content


class TestFormatLogContent:
    def test_basic_format(self) -> None:
        content = format_log_content(
            header="TEST HEADER",
            timestamp_iso="2025-01-15T14:30:00+00:00",
            phase_id="phase-01",
            iteration=3,
            backend_name="claude",
            command_str="claude -p prompt.md",
            output="test output",
            exit_code=0,
            duration=42.5,
            signals=["PHASE_COMPLETE"],
        )
        assert "TEST HEADER" in content
        assert "phase-01" in content
        assert "Iteration:   3" in content
        assert "Backend:     claude" in content
        assert "test output" in content
        assert "42.5s" in content
        assert "PHASE_COMPLETE" in content
        assert "+00:00" in content

    def test_empty_signals(self) -> None:
        content = format_log_content(
            header="HEADER",
            timestamp_iso="2025-01-15T14:30:00+00:00",
            phase_id="phase-01",
            iteration=1,
            backend_name="gemini",
            command_str="gemini --yolo",
            output="output",
            exit_code=0,
            duration=1.0,
            signals=[],
        )
        assert "Signals:     None" in content

    def test_multiple_signals(self) -> None:
        content = format_log_content(
            header="HEADER",
            timestamp_iso="2025-01-15T14:30:00+00:00",
            phase_id="phase-01",
            iteration=1,
            backend_name="claude",
            command_str="claude -p",
            output="output",
            exit_code=0,
            duration=1.0,
            signals=["PHASE_COMPLETE", "LOOP_COMPLETE"],
        )
        assert "PHASE_COMPLETE, LOOP_COMPLETE" in content
