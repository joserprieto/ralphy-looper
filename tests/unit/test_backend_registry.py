"""
Tests for backend registry typing.
"""

from __future__ import annotations

from ralph.adapters.backends import REGISTRY
from ralph.adapters.backends.base import BaseBackend


class TestBackendRegistry:
    def test_registry_values_are_base_backend_subclasses(self) -> None:
        for name, cls in REGISTRY.items():
            assert issubclass(cls, BaseBackend), f"{name} is not a BaseBackend subclass"
