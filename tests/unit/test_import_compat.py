"""
Tests for import backward compatibility.

Ensures that FileStateManager can be imported from both
the new canonical location and the legacy location.
"""

from __future__ import annotations


class TestImportCompat:
    def test_file_state_manager_importable_from_adapters_state(self) -> None:
        from ralph.adapters.state import FileStateManager

        assert FileStateManager is not None

    def test_file_state_manager_importable_from_app_state(self) -> None:
        from ralph.app.state import FileStateManager

        assert FileStateManager is not None

    def test_both_imports_are_same_class(self) -> None:
        from ralph.adapters.state import FileStateManager as AdapterFSM
        from ralph.app.state import FileStateManager as AppFSM

        assert AdapterFSM is AppFSM
