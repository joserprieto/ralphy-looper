"""
CLI adapter - Typer-based command-line interface.

This adapter provides the user-facing CLI using Typer.
It wires together the application components and handles output.
"""

from __future__ import annotations

from ralph.adapters.cli.typer_app import app

__all__ = ["app"]
