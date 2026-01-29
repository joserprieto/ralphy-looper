"""
Gemini backend - Implementation for Gemini CLI.

Implements BackendPort for the Gemini AI coding assistant.
"""

from __future__ import annotations

from ralph.adapters.backends.base import BaseBackend


class GeminiBackend(BaseBackend):
    """
    Backend adapter for Gemini CLI.

    Default configuration:
    - Command: gemini
    - Flags: --yolo
    - Prompt mode: stdin (prompt piped to stdin)
    """

    _name = "gemini"
    _default_command = "gemini"
    _default_flags = ("--yolo",)
    _default_prompt_mode = "stdin"
