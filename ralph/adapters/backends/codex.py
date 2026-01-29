"""
Codex backend - Implementation for OpenAI Codex CLI.

Implements BackendPort for the OpenAI Codex coding assistant.
"""

from __future__ import annotations

from ralph.adapters.backends.base import BaseBackend


class CodexBackend(BaseBackend):
    """
    Backend adapter for OpenAI Codex CLI.

    Default configuration:
    - Command: codex
    - Flags: --full-auto (autonomous mode)
    - Prompt mode: file (prompt as argument)
    """

    _name = "codex"
    _default_command = "codex"
    _default_flags = ("--full-auto",)
    _default_prompt_mode = "file"
