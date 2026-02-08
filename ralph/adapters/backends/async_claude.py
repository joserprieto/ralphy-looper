"""Async Claude backend adapter."""

from __future__ import annotations

from ralph.adapters.backends.async_base import AsyncBaseBackend


class AsyncClaudeBackend(AsyncBaseBackend):
    """Async Claude Code CLI backend."""

    _name = "claude"
    _default_command = "claude"
    _default_flags = ("-p", "--dangerously-skip-permissions")
    _default_prompt_mode = "file"
