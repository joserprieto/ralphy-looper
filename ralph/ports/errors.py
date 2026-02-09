"""
Error classification — Semantic error types for backend failures.

Maps exit codes from backend processes to domain-specific error kinds,
allowing consumers (CLI, callbacks) to react differently to each type.
"""

from __future__ import annotations

from enum import Enum


class ErrorKind(Enum):
    """Classification of backend execution errors."""

    TIMEOUT = "timeout"
    NOT_FOUND = "not_found"
    EXECUTION_FAILURE = "execution_failure"
    CANCELLED = "cancelled"
    UNKNOWN = "unknown"


def classify_exit_code(exit_code: int) -> ErrorKind | None:
    """
    Map a backend exit code to an ErrorKind.

    Returns None for success (exit_code == 0).

    Exit code conventions (from BaseBackend):
        -1 → TIMEOUT
        -2 → NOT_FOUND
        -3 → CANCELLED
        >0 → EXECUTION_FAILURE
        other → UNKNOWN
    """
    if exit_code == 0:
        return None
    mapping: dict[int, ErrorKind] = {
        -1: ErrorKind.TIMEOUT,
        -2: ErrorKind.NOT_FOUND,
        -3: ErrorKind.CANCELLED,
    }
    if exit_code in mapping:
        return mapping[exit_code]
    return ErrorKind.EXECUTION_FAILURE if exit_code > 0 else ErrorKind.UNKNOWN
