"""
Tests for ErrorKind classification (M5).

TDD: These tests verify that backend exit codes are correctly
mapped to semantic error types.
"""

from __future__ import annotations

from ralph.ports.errors import ErrorKind, classify_exit_code


class TestErrorClassification:
    def test_success_returns_none(self) -> None:
        assert classify_exit_code(0) is None

    def test_timeout_exit_code(self) -> None:
        assert classify_exit_code(-1) == ErrorKind.TIMEOUT

    def test_not_found_exit_code(self) -> None:
        assert classify_exit_code(-2) == ErrorKind.NOT_FOUND

    def test_cancelled_exit_code(self) -> None:
        assert classify_exit_code(-3) == ErrorKind.CANCELLED

    def test_positive_exit_code_is_execution_failure(self) -> None:
        assert classify_exit_code(1) == ErrorKind.EXECUTION_FAILURE
        assert classify_exit_code(127) == ErrorKind.EXECUTION_FAILURE

    def test_unknown_negative_exit_code(self) -> None:
        assert classify_exit_code(-99) == ErrorKind.UNKNOWN
