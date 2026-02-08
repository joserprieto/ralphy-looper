"""
Backend adapters - LLM backend implementations.

Each backend implements the BackendPort protocol using the Strategy pattern.
New backends can be added by creating a new class and registering it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ralph.adapters.backends.async_base import AsyncBaseBackend
from ralph.adapters.backends.async_claude import AsyncClaudeBackend
from ralph.adapters.backends.async_codex import AsyncCodexBackend
from ralph.adapters.backends.async_gemini import AsyncGeminiBackend
from ralph.adapters.backends.base import BaseBackend
from ralph.adapters.backends.claude import ClaudeBackend
from ralph.adapters.backends.codex import CodexBackend
from ralph.adapters.backends.gemini import GeminiBackend

if TYPE_CHECKING:
    from ralph.ports.async_backend import AsyncBackendPort
    from ralph.ports.backend import BackendPort

__all__ = [
    "AsyncClaudeBackend",
    "AsyncCodexBackend",
    "AsyncGeminiBackend",
    "ClaudeBackend",
    "CodexBackend",
    "GeminiBackend",
    "REGISTRY",
    "ASYNC_REGISTRY",
    "get_backend",
    "get_async_backend",
]

# Registry maps backend names to their implementation classes
REGISTRY: dict[str, type[BaseBackend]] = {
    "claude": ClaudeBackend,
    "codex": CodexBackend,
    "gemini": GeminiBackend,
}


def get_backend(
    name: str,
    *,
    command: str | None = None,
    flags: tuple[str, ...] | None = None,
    prompt_mode: str | None = None,
) -> BackendPort:
    """
    Factory function to create a backend instance.

    Args:
        name: Backend identifier (must be in REGISTRY).
        command: Override the default command.
        flags: Override the default flags.
        prompt_mode: How to pass prompt ('file' or 'stdin').

    Returns:
        Backend instance implementing BackendPort.

    Raises:
        KeyError: If backend name is not in registry.
    """
    if name not in REGISTRY:
        raise KeyError(f"Unknown backend: {name}. Available: {list(REGISTRY.keys())}")

    backend_class = REGISTRY[name]
    return backend_class(command=command, flags=flags, prompt_mode=prompt_mode)


# Async registry maps backend names to their async implementation classes
ASYNC_REGISTRY: dict[str, type[AsyncBaseBackend]] = {
    "claude": AsyncClaudeBackend,
    "codex": AsyncCodexBackend,
    "gemini": AsyncGeminiBackend,
}


def get_async_backend(
    name: str,
    *,
    command: str | None = None,
    flags: tuple[str, ...] | None = None,
    prompt_mode: str | None = None,
) -> AsyncBackendPort:
    """
    Factory function to create an async backend instance.

    Args:
        name: Backend identifier (must be in ASYNC_REGISTRY).
        command: Override the default command.
        flags: Override the default flags.
        prompt_mode: How to pass prompt ('file' or 'stdin').

    Returns:
        Async backend instance implementing AsyncBackendPort.

    Raises:
        KeyError: If backend name is not in registry.
    """
    if name not in ASYNC_REGISTRY:
        raise KeyError(f"Unknown async backend: {name}. Available: {list(ASYNC_REGISTRY.keys())}")

    backend_class = ASYNC_REGISTRY[name]
    return backend_class(command=command, flags=flags, prompt_mode=prompt_mode)
