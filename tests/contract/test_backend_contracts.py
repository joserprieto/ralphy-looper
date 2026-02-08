"""
Contract tests — verify implementations satisfy their port protocols.

These tests ensure structural typing compliance without runtime_checkable.
"""

from __future__ import annotations

from pathlib import Path

from ralph.adapters.backends.async_claude import AsyncClaudeBackend
from ralph.adapters.backends.async_codex import AsyncCodexBackend
from ralph.adapters.backends.async_gemini import AsyncGeminiBackend
from ralph.adapters.backends.claude import ClaudeBackend
from ralph.adapters.backends.codex import CodexBackend
from ralph.adapters.backends.gemini import GeminiBackend
from ralph.adapters.config.yaml_loader import YamlConfigLoader
from ralph.app.state import FileStateManager


class TestSyncBackendContracts:
    """Verify sync backends satisfy BackendPort protocol."""

    def _verify_backend_protocol(self, backend: object) -> None:
        """Check that backend has name, build_command, execute."""
        assert hasattr(backend, "name")
        assert isinstance(backend.name, str)  # type: ignore[union-attr]
        assert hasattr(backend, "build_command")
        assert callable(backend.build_command)  # type: ignore[union-attr]
        assert hasattr(backend, "execute")
        assert callable(backend.execute)  # type: ignore[union-attr]
        # Verify build_command signature works
        cmd = backend.build_command(Path("/tmp/test.md"))  # type: ignore[union-attr]
        assert isinstance(cmd, list)

    def test_claude_satisfies_sync_protocol(self) -> None:
        self._verify_backend_protocol(ClaudeBackend())

    def test_gemini_satisfies_sync_protocol(self) -> None:
        self._verify_backend_protocol(GeminiBackend())

    def test_codex_satisfies_sync_protocol(self) -> None:
        self._verify_backend_protocol(CodexBackend())


class TestAsyncBackendContracts:
    """Verify async backends satisfy AsyncBackendPort protocol."""

    def _verify_async_backend_protocol(self, backend: object) -> None:
        """Check that backend has name, build_command, async execute."""
        assert hasattr(backend, "name")
        assert isinstance(backend.name, str)  # type: ignore[union-attr]
        assert hasattr(backend, "build_command")
        assert callable(backend.build_command)  # type: ignore[union-attr]
        assert hasattr(backend, "execute")
        assert callable(backend.execute)  # type: ignore[union-attr]
        # Verify build_command works
        cmd = backend.build_command(Path("/tmp/test.md"))  # type: ignore[union-attr]
        assert isinstance(cmd, list)

    def test_async_claude_satisfies_async_protocol(self) -> None:
        self._verify_async_backend_protocol(AsyncClaudeBackend())

    def test_async_gemini_satisfies_async_protocol(self) -> None:
        self._verify_async_backend_protocol(AsyncGeminiBackend())

    def test_async_codex_satisfies_async_protocol(self) -> None:
        self._verify_async_backend_protocol(AsyncCodexBackend())


class TestInfrastructureContracts:
    """Verify infrastructure adapters satisfy their port protocols."""

    def test_state_manager_satisfies_protocol(self, tmp_path: Path) -> None:
        mgr = FileStateManager(tmp_path / "state")
        assert hasattr(mgr, "load")
        assert hasattr(mgr, "save")
        assert hasattr(mgr, "reset")
        state = mgr.load()
        assert hasattr(state, "phase_index")
        assert hasattr(state, "iteration")

    def test_config_loader_satisfies_protocol(self) -> None:
        loader = YamlConfigLoader()
        assert hasattr(loader, "load")
        assert callable(loader.load)
