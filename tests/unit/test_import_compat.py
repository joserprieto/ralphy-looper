"""
Tests for import locations.

Ensures that FileStateManager can be imported from the canonical
adapter location and from the top-level ralph package.
"""

from __future__ import annotations


class TestImportLocations:
    def test_filestate_importable_from_adapters(self) -> None:
        from ralph.adapters.state import FileStateManager

        assert FileStateManager is not None

    def test_filestate_importable_from_ralph(self) -> None:
        from ralph import FileStateManager

        assert FileStateManager is not None

    def test_both_imports_are_same_class(self) -> None:
        from ralph import FileStateManager as TopFSM
        from ralph.adapters.state import FileStateManager as AdapterFSM

        assert AdapterFSM is TopFSM
