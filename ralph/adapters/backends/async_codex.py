"""Async Codex backend adapter."""

from __future__ import annotations

from ralph.adapters.backends.async_base import AsyncBaseBackend


class AsyncCodexBackend(AsyncBaseBackend):
    """Async OpenAI Codex CLI backend."""

    _name = "codex"
    _default_command = "codex"
    _default_flags = ("--full-auto",)
    _default_prompt_mode = "file"
