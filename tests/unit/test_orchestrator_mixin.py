"""
Tests for _OrchestratorMixin shared logic.

TDD: These tests were written BEFORE the mixin implementation.
"""

from __future__ import annotations

from pathlib import Path

from ralph.app._mixin import _OrchestratorMixin
from tests.mothers.config_mother import ConfigMother


class ConcreteMixin(_OrchestratorMixin):
    """Concrete class for testing the mixin."""

    pass


class TestOrchestratorMixin:
    def test_detect_signals_loop_complete(self) -> None:
        config = ConfigMother.config()
        mixin = ConcreteMixin()
        mixin._config = config  # type: ignore[attr-defined]

        signals = mixin._detect_signals("output with LOOP_COMPLETE here")
        assert "LOOP_COMPLETE" in signals

    def test_detect_signals_phase_complete(self) -> None:
        config = ConfigMother.config()
        mixin = ConcreteMixin()
        mixin._config = config  # type: ignore[attr-defined]

        signals = mixin._detect_signals("output with PHASE_COMPLETE here")
        assert "PHASE_COMPLETE" in signals

    def test_detect_signals_none(self) -> None:
        config = ConfigMother.config()
        mixin = ConcreteMixin()
        mixin._config = config  # type: ignore[attr-defined]

        signals = mixin._detect_signals("nothing special here")
        assert signals == []

    def test_run_dry_validates_prompts(self, tmp_path: Path) -> None:
        prompt = tmp_path / "existing.md"
        prompt.write_text("test")
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt),),
        )
        mixin = ConcreteMixin()
        mixin._config = config  # type: ignore[attr-defined]

        errors = mixin.run_dry()
        assert errors == []

    def test_run_dry_detects_missing_prompt(self) -> None:
        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=Path("/nonexistent/prompt.md")),),
        )
        mixin = ConcreteMixin()
        mixin._config = config  # type: ignore[attr-defined]

        errors = mixin.run_dry()
        assert len(errors) == 1
        assert "not found" in errors[0].lower() or "Prompt file not found" in errors[0]

    def test_signal_not_detected_as_substring(self) -> None:
        """'NOT_PHASE_COMPLETE' should NOT trigger PHASE_COMPLETE detection."""
        config = ConfigMother.config()
        mixin = ConcreteMixin()
        mixin._config = config  # type: ignore[attr-defined]

        signals = mixin._detect_signals("NOT_PHASE_COMPLETE")
        assert "PHASE_COMPLETE" not in signals

    def test_signal_detected_at_line_boundary(self) -> None:
        """Signal on its own line should be detected."""
        config = ConfigMother.config()
        mixin = ConcreteMixin()
        mixin._config = config  # type: ignore[attr-defined]

        signals = mixin._detect_signals("output\nPHASE_COMPLETE\nmore")
        assert "PHASE_COMPLETE" in signals

    def test_signal_detected_with_suffix(self) -> None:
        """'PHASE_COMPLETE: phase-01' should detect PHASE_COMPLETE."""
        config = ConfigMother.config()
        mixin = ConcreteMixin()
        mixin._config = config  # type: ignore[attr-defined]

        signals = mixin._detect_signals("PHASE_COMPLETE: phase-01")
        assert "PHASE_COMPLETE" in signals

    def test_signal_constants_defined(self) -> None:
        """Signal constants should be defined and match expected values."""
        from ralph.app._mixin import _SIGNAL_LOOP, _SIGNAL_PHASE

        assert _SIGNAL_LOOP == "LOOP_COMPLETE"
        assert _SIGNAL_PHASE == "PHASE_COMPLETE"

    def test_detect_signals_uses_constants(self) -> None:
        """_detect_signals should return the constant values."""
        from ralph.app._mixin import _SIGNAL_LOOP, _SIGNAL_PHASE

        config = ConfigMother.config()
        mixin = ConcreteMixin()
        mixin._config = config  # type: ignore[attr-defined]

        signals = mixin._detect_signals("output with LOOP_COMPLETE here")
        assert _SIGNAL_LOOP in signals

        signals = mixin._detect_signals("output with PHASE_COMPLETE here")
        assert _SIGNAL_PHASE in signals

    def test_format_log_content(self) -> None:
        mixin = ConcreteMixin()

        content = mixin._format_log_content(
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
        assert "test output" in content
        assert "42.5s" in content
        assert "PHASE_COMPLETE" in content
        assert "+00:00" in content
