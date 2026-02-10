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

    def test_orchestrator_importable(self) -> None:
        from ralph.app.orchestrator import Orchestrator

        assert Orchestrator is not None

    def test_subprocess_backend_importable(self) -> None:
        from ralph.adapters.backends.subprocess import SubprocessBackend

        assert SubprocessBackend is not None

    def test_status_types_importable(self) -> None:
        from ralph.ports.status import HealthStatus, LoopStatus

        assert HealthStatus is not None
        assert LoopStatus is not None

    def test_all_ports_exportable(self) -> None:
        from ralph.ports import (
            BackendPort,
            ConfigPort,
            HealthStatus,
            LoopPhaseState,
            LoopState,
            LoopStatus,
            OrchestratorConfig,
            PhaseConfig,
            StatePort,
            VerificationPort,
            VerificationResult,
        )

        assert all(
            [
                BackendPort,
                ConfigPort,
                HealthStatus,
                LoopPhaseState,
                LoopState,
                LoopStatus,
                OrchestratorConfig,
                PhaseConfig,
                StatePort,
                VerificationPort,
                VerificationResult,
            ]
        )

    def test_verification_adapter_importable(self) -> None:
        from ralph.adapters.verification import BackendVerifier

        assert BackendVerifier is not None

    def test_consensus_importable(self) -> None:
        from ralph.ports.consensus import check_consensus, resolve_min_pass

        assert check_consensus is not None
        assert resolve_min_pass is not None

    def test_verifying_state_exists(self) -> None:
        from ralph.ports.status import LoopPhaseState

        assert LoopPhaseState.VERIFYING.value == "verifying"

    def test_stream_processor_importable(self) -> None:
        from ralph.adapters.backends.claude_stream import (
            ClaudeStreamProcessor,
            StreamEvent,
            parse_stream_line,
        )

        assert ClaudeStreamProcessor is not None
        assert StreamEvent is not None
        assert parse_stream_line is not None

    def test_execution_metadata_importable(self) -> None:
        from ralph.ports.execution import ExecutionMetadata

        assert ExecutionMetadata is not None

    def test_stream_event_types_importable(self) -> None:
        from ralph.adapters.backends.claude_stream import (
            AssistantMessageEvent,
            ResultEvent,
            SystemInitEvent,
            TextDeltaEvent,
        )

        assert all(
            [
                SystemInitEvent,
                TextDeltaEvent,
                AssistantMessageEvent,
                ResultEvent,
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
