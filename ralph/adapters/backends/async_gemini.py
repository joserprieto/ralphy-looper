"""Async Gemini backend adapter."""

from __future__ import annotations

from ralph.adapters.backends.async_base import AsyncBaseBackend


class AsyncGeminiBackend(AsyncBaseBackend):
    """Async Gemini CLI backend."""

    _name = "gemini"
    _default_command = "gemini"
    _default_flags = ("--yolo",)
    _default_prompt_mode = "stdin"
