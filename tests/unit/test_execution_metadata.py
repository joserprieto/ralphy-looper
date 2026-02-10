"""Tests for ExecutionMetadata in ports/execution.py."""

from __future__ import annotations

import pytest

from ralph.ports.execution import ExecutionMetadata


class TestExecutionMetadata:
    def test_importable_from_ports_execution(self) -> None:
        assert ExecutionMetadata is not None

    def test_frozen_dataclass(self) -> None:
        meta = ExecutionMetadata()
        with pytest.raises(AttributeError):
            meta.model = "changed"  # type: ignore[misc]

    def test_default_values(self) -> None:
        meta = ExecutionMetadata()
        assert meta.model is None
        assert meta.input_tokens == 0
        assert meta.output_tokens == 0
        assert meta.cost_usd is None
        assert meta.duration_api_ms is None
        assert meta.num_turns is None
        assert meta.tool_uses == ()

    def test_custom_values(self) -> None:
        meta = ExecutionMetadata(
            model="claude-sonnet-4-5",
            input_tokens=100,
            output_tokens=50,
            cost_usd=0.05,
            duration_api_ms=5000,
            num_turns=3,
            tool_uses=("Read", "Edit"),
        )
        assert meta.model == "claude-sonnet-4-5"
        assert meta.input_tokens == 100
        assert meta.output_tokens == 50
        assert meta.cost_usd == 0.05
        assert meta.duration_api_ms == 5000
        assert meta.num_turns == 3
        assert meta.tool_uses == ("Read", "Edit")
