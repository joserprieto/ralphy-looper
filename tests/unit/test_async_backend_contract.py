"""
Tests for AsyncBackendPort protocol contract.

TDD: These tests were written BEFORE the implementation.
Verifies that the protocol defines the expected interface.
"""

from __future__ import annotations

from pathlib import Path

from ralph.ports.async_backend import AsyncBackendPort
from tests.mothers.backend_mother import FakeAsyncBackend


class TestAsyncBackendProtocol:
    def test_protocol_requires_name(self) -> None:
        """Protocol must define a name property."""
        assert hasattr(AsyncBackendPort, "name")

    def test_protocol_requires_execute(self) -> None:
        """Protocol must define an async execute method."""
        assert hasattr(AsyncBackendPort, "execute")

    def test_protocol_requires_build_command(self) -> None:
        """Protocol must define a build_command method."""
        assert hasattr(AsyncBackendPort, "build_command")

    def test_mock_satisfies_protocol(self) -> None:
        """FakeAsyncBackend must satisfy AsyncBackendPort protocol."""
        backend = FakeAsyncBackend()
        # Structural typing check: if it has name, build_command, execute -> it satisfies
        assert isinstance(backend.name, str)
        assert callable(backend.build_command)
        assert callable(backend.execute)
        cmd = backend.build_command(Path("/tmp/test.md"))
        assert isinstance(cmd, list)
