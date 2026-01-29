"""
Entry point for running Ralph as a module.

Usage:
    python -m ralph [config.yaml]
    python -m ralph --dry-run config.yaml
    python -m ralph --help
"""

from __future__ import annotations

from ralph.adapters.cli import app

if __name__ == "__main__":
    app()
