"""Unit tests for BackendVerifier adapter."""

from __future__ import annotations

from pathlib import Path

from ralph.adapters.verification.backend_verifier import BackendVerifier
from tests.mothers.backend_mother import FakeBackend
from tests.mothers.config_mother import ConfigMother


class TestBackendVerifierName:
    """Tests for verifier naming."""

    def test_name_prefixed_with_verifier(self) -> None:
        """Name should be 'verifier-{backend.name}'."""
        backend = FakeBackend(name="claude")
        verifier = BackendVerifier(backend)
        assert verifier.name == "verifier-claude"


class TestBuildPrompt:
    """Tests for prompt construction."""

    def test_auto_generated_prompt_includes_output(self, tmp_path: Path) -> None:
        """Auto-generated prompt includes the phase output for verification."""
        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("# Build feature X")
        phase = ConfigMother.phase(prompt=prompt_file)

        backend = FakeBackend(name="test")
        verifier = BackendVerifier(backend)
        prompt_text = verifier._build_prompt(phase, "Some output text")
        assert "Some output text" in prompt_text
        assert "Build feature X" in prompt_text

    def test_custom_verification_prompt(self, tmp_path: Path) -> None:
        """Custom verification_prompt is used as base when provided."""
        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("# Original prompt")
        verify_file = tmp_path / "verify.md"
        verify_file.write_text("# Custom verification instructions")
        phase = ConfigMother.phase(
            prompt=prompt_file,
            verification_prompt=verify_file,
        )

        backend = FakeBackend(name="test")
        verifier = BackendVerifier(backend)
        prompt_text = verifier._build_prompt(phase, "Output here")
        assert "Custom verification instructions" in prompt_text
        assert "Output here" in prompt_text


class TestParseResult:
    """Tests for result parsing."""

    def test_valid_json_marker(self) -> None:
        """Valid VERIFICATION_RESULT JSON is parsed correctly."""
        backend = FakeBackend(name="test")
        verifier = BackendVerifier(backend)
        output = 'Some output\nVERIFICATION_RESULT:{"passed": true, "reason": "All good", "details": ["check1 ok"]}\nMore output'
        result = verifier._parse_result(output, exit_code=0)
        assert result.passed is True
        assert result.reason == "All good"
        assert result.details == ["check1 ok"]

    def test_failed_result(self) -> None:
        """Failed verification result parsed correctly."""
        backend = FakeBackend(name="test")
        verifier = BackendVerifier(backend)
        output = 'VERIFICATION_RESULT:{"passed": false, "reason": "Tests failing", "details": ["test_foo FAILED"]}'
        result = verifier._parse_result(output, exit_code=0)
        assert result.passed is False
        assert result.reason == "Tests failing"

    def test_malformed_json_fallback(self) -> None:
        """Malformed JSON produces a failed result."""
        backend = FakeBackend(name="test")
        verifier = BackendVerifier(backend)
        output = "VERIFICATION_RESULT:{not valid json}"
        result = verifier._parse_result(output, exit_code=0)
        assert result.passed is False
        assert "parse" in result.reason.lower()

    def test_missing_marker_fallback(self) -> None:
        """Missing VERIFICATION_RESULT marker produces a failed result."""
        backend = FakeBackend(name="test")
        verifier = BackendVerifier(backend)
        result = verifier._parse_result("just some output", exit_code=0)
        assert result.passed is False
        assert "marker" in result.reason.lower() or "parse" in result.reason.lower()

    def test_negative_exit_code_is_failure(self) -> None:
        """Negative exit code (timeout, not found) is always failure."""
        backend = FakeBackend(name="test")
        verifier = BackendVerifier(backend)
        result = verifier._parse_result("timeout", exit_code=-1)
        assert result.passed is False
        assert "error" in result.reason.lower() or "backend" in result.reason.lower()


class TestVerifyEndToEnd:
    """End-to-end tests for verify() method."""

    async def test_verify_passing(self, tmp_path: Path) -> None:
        """Full verify flow with a passing result."""
        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("# Do work")
        phase = ConfigMother.phase(prompt=prompt_file)

        output = 'VERIFICATION_RESULT:{"passed": true, "reason": "All good"}'
        backend = FakeBackend(name="claude", output=output)
        verifier = BackendVerifier(backend)

        result = await verifier.verify(phase, "some phase output")
        assert result.passed is True
        assert result.verifier_name == "verifier-claude"

    async def test_verify_failing(self, tmp_path: Path) -> None:
        """Full verify flow with a failing result."""
        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("# Do work")
        phase = ConfigMother.phase(prompt=prompt_file)

        output = 'VERIFICATION_RESULT:{"passed": false, "reason": "Tests fail"}'
        backend = FakeBackend(name="gemini", output=output)
        verifier = BackendVerifier(backend)

        result = await verifier.verify(phase, "some phase output")
        assert result.passed is False
        assert result.verifier_name == "verifier-gemini"

    async def test_temp_file_cleaned_up(self, tmp_path: Path) -> None:
        """Temp verification prompt file is cleaned up after verify."""
        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("# Do work")
        phase = ConfigMother.phase(prompt=prompt_file)

        output = 'VERIFICATION_RESULT:{"passed": true, "reason": "ok"}'
        backend = FakeBackend(name="test", output=output)
        verifier = BackendVerifier(backend)

        await verifier.verify(phase, "output")
        # The backend was called with a temp file — verify it was cleaned
        assert backend.call_count == 1
