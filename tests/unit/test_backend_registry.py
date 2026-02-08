"""
Tests for backend registry typing.
"""

from __future__ import annotations

from ralph.adapters.backends import ASYNC_REGISTRY, REGISTRY
from ralph.adapters.backends.async_base import AsyncBaseBackend
from ralph.adapters.backends.base import BaseBackend


class TestBackendRegistry:
    def test_registry_values_are_base_backend_subclasses(self) -> None:
        for name, cls in REGISTRY.items():
            assert issubclass(cls, BaseBackend), f"{name} is not a BaseBackend subclass"

    def test_async_registry_values_are_async_base_backend_subclasses(self) -> None:
        for name, cls in ASYNC_REGISTRY.items():
            assert issubclass(cls, AsyncBaseBackend), f"{name} is not an AsyncBaseBackend subclass"
