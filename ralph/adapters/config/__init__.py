"""
Configuration adapters - External config format loaders.

Implements the Anti-Corruption Layer (ACL) pattern to isolate
the application from external configuration format details.
"""

from __future__ import annotations

from ralph.adapters.config.yaml_loader import YamlConfigLoader

__all__ = ["YamlConfigLoader"]
