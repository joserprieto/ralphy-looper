"""
Contract tests — verify implementations satisfy their port protocols.

These tests ensure structural typing compliance without runtime_checkable.
"""

from __future__ import annotations

import inspect
from pathlib import Path

from ralph.adapters.backends import get_backend
from ralph.adapters.backends.subprocess import SubprocessBackend
from ralph.adapters.config.yaml_loader import YamlConfigLoader
from ralph.adapters.state import FileStateManager
from tests.mothers.backend_mother import FakeBackend


class TestBackendContracts:
    """Verify backends satisfy BackendPort protocol."""

    def _verify_backend_protocol(self, backend: object) -> None:
        """Check that backend has name, build_command, execute."""
        assert hasattr(backend, "name")
        assert isinstance(backend.name, str)
        assert hasattr(backend, "build_command")
        assert callable(backend.build_command)
        assert hasattr(backend, "execute")
        assert callable(backend.execute)
        cmd = backend.build_command(Path("/tmp/test.md"))
        assert isinstance(cmd, list)

    def test_claude_satisfies_protocol(self) -> None:
        self._verify_backend_protocol(get_backend("claude"))

    def test_gemini_satisfies_protocol(self) -> None:
        self._verify_backend_protocol(get_backend("gemini"))

    def test_codex_satisfies_protocol(self) -> None:
        self._verify_backend_protocol(get_backend("codex"))

    def test_backend_execute_accepts_on_output(self) -> None:
        """All backends must accept keyword-only on_output parameter."""
        for backend_source in (SubprocessBackend, FakeBackend):
            sig = inspect.signature(backend_source.execute)
            assert "on_output" in sig.parameters, (
                f"{backend_source.__name__}.execute() missing on_output parameter"
            )
            param = sig.parameters["on_output"]
            assert param.kind == inspect.Parameter.KEYWORD_ONLY
            assert param.default is None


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
