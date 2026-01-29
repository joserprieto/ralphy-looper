"""
Claude backend - Implementation for Claude CLI.

Implements BackendPort for the Claude AI coding assistant.
"""

from __future__ import annotations

from ralph.adapters.backends.base import BaseBackend


class ClaudeBackend(BaseBackend):
    """
    Backend adapter for Claude CLI.

    Default configuration:
    - Command: claude
    - Flags: -p --dangerously-skip-permissions
    - Prompt mode: file (prompt passed as argument)
    """

    _name = "claude"
    _default_command = "claude"
    _default_flags = ("-p", "--dangerously-skip-permissions")
    _default_prompt_mode = "file"
