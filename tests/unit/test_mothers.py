"""
Tests for Test Mothers with Faker integration.

Verifies that Mothers generate randomized but valid test data,
and that each call produces unique defaults (not hardcoded).
"""

from __future__ import annotations

from tests.mothers.backend_mother import BackendMother, FakeAsyncBackend, FakeBackend
from tests.mothers.config_mother import ConfigMother
from tests.mothers.state_mother import StateMother


class TestConfigMotherFaker:
    """ConfigMother generates randomized defaults via Faker."""

    def test_phase_generates_unique_ids(self) -> None:
        """Two default phases should have different IDs."""
        p1 = ConfigMother.phase()
        p2 = ConfigMother.phase()
        assert p1.id != p2.id

    def test_phase_explicit_id_overrides_faker(self) -> None:
        """Explicit values take precedence over Faker."""
        p = ConfigMother.phase(id="my-phase")
        assert p.id == "my-phase"

    def test_config_generates_unique_state_dirs(self) -> None:
        """Two default configs should have different state dirs."""
        c1 = ConfigMother.config()
        c2 = ConfigMother.config()
        assert c1.state_dir != c2.state_dir

    def test_config_explicit_values_override(self) -> None:
        """Explicit values take precedence over Faker."""
        c = ConfigMother.config(backend_name="claude")
        assert c.backend_name == "claude"

    def test_phase_generates_names(self) -> None:
        """Default phase has a non-empty generated name."""
        p = ConfigMother.phase()
        assert p.name is not None
        assert len(p.name) > 0

    def test_multi_phase_generates_numbered_ids(self) -> None:
        """Multi-phase config generates numbered phase IDs."""
        c = ConfigMother.multi_phase_config(num_phases=3)
        ids = [p.id for p in c.phases]
        assert len(ids) == 3
        assert all("phase-" in pid for pid in ids)


class TestBackendMotherFaker:
    """BackendMother generates randomized output via Faker."""

    def test_fake_generates_unique_output(self) -> None:
        """Two default fakes should have different output."""
        b1 = BackendMother.fake()
        b2 = BackendMother.fake()
        assert b1._default_output != b2._default_output

    def test_fake_explicit_output_overrides(self) -> None:
        """Explicit output takes precedence."""
        b = BackendMother.fake(output="custom output")
        assert b._default_output == "custom output"

    def test_fake_async_generates_unique_output(self) -> None:
        """Two default async fakes should have different output."""
        b1 = BackendMother.fake_async()
        b2 = BackendMother.fake_async()
        assert b1._default_output != b2._default_output

    def test_fake_backend_has_name(self) -> None:
        """Fake backend has a generated name."""
        b = FakeBackend()
        assert len(b.name) > 0

    def test_fake_async_backend_has_name(self) -> None:
        """Fake async backend has a generated name."""
        b = FakeAsyncBackend()
        assert len(b.name) > 0


class TestStateMotherFaker:
    """StateMother generates randomized defaults via Faker."""

    def test_default_state_is_valid(self) -> None:
        """Default state has valid phase_index and iteration."""
        s = StateMother.default()
        assert s.phase_index >= 0
        assert s.iteration >= 1

    def test_fake_manager_works(self) -> None:
        """Fake manager still supports load/save."""
        mgr = StateMother.fake_manager()
        state = mgr.load()
        assert state.phase_index >= 0
        mgr.save(state)
        assert mgr.save_count == 1
