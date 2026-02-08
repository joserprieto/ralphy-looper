"""
Smoke tests — verify basic imports and CLI work.

These are the fastest, most basic sanity checks.
"""

from __future__ import annotations

import subprocess
import sys


class TestImports:
    def test_import_ralph(self) -> None:
        import ralph

        assert ralph is not None

    def test_version_exists(self) -> None:
        from ralph import __version__

        assert isinstance(__version__, str)
        assert len(__version__.split(".")) == 3

    def test_sync_orchestrator_importable(self) -> None:
        from ralph.app.orchestrator import Orchestrator

        assert Orchestrator is not None

    def test_async_orchestrator_importable(self) -> None:
        from ralph.app.async_orchestrator import AsyncOrchestrator

        assert AsyncOrchestrator is not None

    def test_all_sync_backends_importable(self) -> None:
        from ralph.adapters.backends.claude import ClaudeBackend
        from ralph.adapters.backends.codex import CodexBackend
        from ralph.adapters.backends.gemini import GeminiBackend

        assert ClaudeBackend is not None
        assert GeminiBackend is not None
        assert CodexBackend is not None

    def test_all_async_backends_importable(self) -> None:
        from ralph.adapters.backends.async_claude import AsyncClaudeBackend
        from ralph.adapters.backends.async_codex import AsyncCodexBackend
        from ralph.adapters.backends.async_gemini import AsyncGeminiBackend

        assert AsyncClaudeBackend is not None
        assert AsyncGeminiBackend is not None
        assert AsyncCodexBackend is not None

    def test_status_types_importable(self) -> None:
        from ralph.ports.status import HealthStatus, LoopStatus

        assert HealthStatus is not None
        assert LoopStatus is not None

    def test_all_ports_exportable(self) -> None:
        from ralph.ports import (
            AsyncBackendPort,
            BackendPort,
            ConfigPort,
            HealthStatus,
            LoopPhaseState,
            LoopState,
            LoopStatus,
            OrchestratorConfig,
            PhaseConfig,
            StatePort,
        )

        assert all(
            [
                AsyncBackendPort,
                BackendPort,
                ConfigPort,
                HealthStatus,
                LoopPhaseState,
                LoopState,
                LoopStatus,
                OrchestratorConfig,
                PhaseConfig,
                StatePort,
            ]
        )


class TestCLI:
    def test_cli_help(self) -> None:
        result = subprocess.run(
            [sys.executable, "-m", "ralph", "--help"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert result.returncode == 0
        assert "ralph" in result.stdout.lower() or "Ralph" in result.stdout
