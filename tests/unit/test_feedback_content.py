"""Unit tests for build_feedback_content() pure function."""

from __future__ import annotations

from ralph.ports.verification import VerificationResult, build_feedback_content


class TestBuildFeedbackContent:
    """Tests for build_feedback_content()."""

    def test_includes_original_prompt(self) -> None:
        original = "Implement the login feature"
        result = build_feedback_content(original, [])
        assert "Implement the login feature" in result

    def test_includes_failing_reason(self) -> None:
        failed = [
            VerificationResult(
                passed=False,
                reason="Tests are failing",
                verifier_name="test-verifier",
            ),
        ]
        result = build_feedback_content("Do the thing", failed)
        assert "Tests are failing" in result

    def test_includes_details_as_list(self) -> None:
        failed = [
            VerificationResult(
                passed=False,
                reason="Some checks failed",
                details=["check1 broken", "check2 broken"],
                verifier_name="lint-verifier",
            ),
        ]
        result = build_feedback_content("Fix lint", failed)
        assert "- check1 broken" in result
        assert "- check2 broken" in result

    def test_excludes_passing_results(self) -> None:
        failed = [
            VerificationResult(
                passed=True,
                reason="All good",
                verifier_name="passing-verifier",
            ),
            VerificationResult(
                passed=False,
                reason="Not good",
                verifier_name="failing-verifier",
            ),
        ]
        result = build_feedback_content("Do stuff", failed)
        assert "All good" not in result
        assert "passing-verifier" not in result
        assert "Not good" in result
        assert "failing-verifier" in result

    def test_empty_results_no_crash(self) -> None:
        original = "Just the prompt, nothing else"
        result = build_feedback_content(original, [])
        assert result == original

    def test_multiple_verifiers(self) -> None:
        failed = [
            VerificationResult(
                passed=False,
                reason="Lint errors found",
                verifier_name="lint-check",
            ),
            VerificationResult(
                passed=False,
                reason="Type errors found",
                details=["line 10: incompatible type"],
                verifier_name="type-check",
            ),
        ]
        result = build_feedback_content("Fix code", failed)
        assert "### Verifier: lint-check" in result
        assert "Lint errors found" in result
        assert "### Verifier: type-check" in result
        assert "Type errors found" in result
        assert "- line 10: incompatible type" in result

    def test_has_verification_feedback_header(self) -> None:
        failed = [
            VerificationResult(
                passed=False,
                reason="Something wrong",
                verifier_name="v1",
            ),
        ]
        result = build_feedback_content("Original prompt", failed)
        assert "## VERIFICATION FEEDBACK" in result
