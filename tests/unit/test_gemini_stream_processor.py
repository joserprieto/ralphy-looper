"""Unit tests for GeminiStreamProcessor."""

from __future__ import annotations

import json

from ralph.adapters.backends.gemini_stream import GeminiStreamProcessor


class TestGeminiStreamProcessor:
    def test_process_line_text_delta_returns_text(self) -> None:
        proc = GeminiStreamProcessor()
        line = json.dumps({"type": "text", "text": "Hello world"})
        assert proc.process_line(line) == "Hello world"

    def test_process_line_init_stores_model(self) -> None:
        proc = GeminiStreamProcessor()
        line = json.dumps({"type": "init", "model": "gemini-1.5-flash"})
        assert proc.process_line(line) == ""
        # Metadata not built yet
        assert proc.execution_metadata is None

    def test_process_line_usage_accumulates_tokens(self) -> None:
        proc = GeminiStreamProcessor()
        line = json.dumps({"type": "usage", "input_tokens": 100, "output_tokens": 50})
        assert proc.process_line(line) == ""
        assert proc.execution_metadata is None

    def test_process_line_complete_builds_metadata(self) -> None:
        proc = GeminiStreamProcessor()
        proc.process_line(json.dumps({"type": "init", "model": "gemini-1.5-flash"}))
        proc.process_line(json.dumps({"type": "usage", "input_tokens": 100, "output_tokens": 50}))

        line = json.dumps({"type": "complete", "status": "success"})
        assert proc.process_line(line) == ""

        metadata = proc.execution_metadata
        assert metadata is not None
        assert metadata.model == "gemini-1.5-flash"
        assert metadata.input_tokens == 100
        assert metadata.output_tokens == 50

    def test_process_line_malformed_json_returns_raw(self) -> None:
        proc = GeminiStreamProcessor()
        line = "not json"
        assert proc.process_line(line) == "not json"

    def test_extra_flags(self) -> None:
        proc = GeminiStreamProcessor()
        assert "--output-format" in proc.extra_flags()
        assert "stream-json" in proc.extra_flags()

    def test_reset_clears_state(self) -> None:
        proc = GeminiStreamProcessor()
        proc.process_line(json.dumps({"type": "init", "model": "gemini-1.5-flash"}))
        proc.process_line(json.dumps({"type": "complete", "status": "success"}))
        assert proc.execution_metadata is not None

        proc.reset()
        assert proc.execution_metadata is None

        # Re-run sequence
        proc.process_line(json.dumps({"type": "init", "model": "gemini-ultra"}))
        proc.process_line(json.dumps({"type": "complete", "status": "success"}))
        assert proc.execution_metadata.model == "gemini-ultra"
