"""
Backend adapters — LLM backend implementations.

Uses a config-based registry (ADR-018) instead of class hierarchy.
Backends are created via get_backend() factory function.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ralph.adapters.backends.claude_stream import ClaudeStreamProcessor
from ralph.adapters.backends.gemini_stream import GeminiStreamProcessor
from ralph.adapters.backends.subprocess import SubprocessBackend

if TYPE_CHECKING:
    from ralph.ports.backend import BackendPort, StreamProcessor

__all__ = [
    "REGISTRY",
    "SubprocessBackend",
    "get_backend",
]

_BACKEND_CONFIGS: dict[str, dict[str, Any]] = {
    "claude": {
        "command": "claude",
        "flags": ("-p", "--dangerously-skip-permissions"),
        "prompt_mode": "stdin",
    },
    "gemini": {
        "command": "gemini",
        "flags": ("--yolo",),
        "prompt_mode": "stdin",
    },
    "codex": {
        "command": "codex",
        "flags": ("--full-auto",),
        "prompt_mode": "file",
    },
}

REGISTRY = _BACKEND_CONFIGS


def get_backend(
    name: str,
    *,
    command: str | None = None,
    flags: tuple[str, ...] | None = None,
    prompt_mode: str | None = None,
    output_format: str = "text",
) -> BackendPort:
    """
    Factory function to create a backend instance.

    Args:
        name: Backend identifier (must be in REGISTRY).
        command: Override the default command.
        flags: Override the default flags.
        prompt_mode: How to pass prompt ('file' or 'stdin').
        output_format: Output format ('text' or 'stream-json').

    Returns:
        Backend instance implementing BackendPort.

    Raises:
        KeyError: If backend name is not in registry.
    """
    if name not in _BACKEND_CONFIGS:
        raise KeyError(f"Unknown backend: {name}. Available: {list(_BACKEND_CONFIGS.keys())}")

    config = _BACKEND_CONFIGS[name]
    processor: StreamProcessor | None = None

    if output_format == "stream-json":
        if name == "claude":
            processor = ClaudeStreamProcessor()
        elif name == "gemini":
            processor = GeminiStreamProcessor()

    return SubprocessBackend(
        name=name,
        command=command or config["command"],
        flags=flags or config["flags"],
        prompt_mode=prompt_mode or config["prompt_mode"],
        line_processor=processor,
    )
