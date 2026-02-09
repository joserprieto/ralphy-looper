"""
Tests for retry backoff (M4).

TDD: These tests verify that the orchestrator applies exponential
backoff delay between retries on backend failure.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from ralph.app.orchestrator import Orchestrator
from tests.mothers.backend_mother import BackendMother
from tests.mothers.config_mother import ConfigMother
from tests.mothers.state_mother import FakeStateManager


class TestRetryBackoff:
    async def test_retry_delay_increases_exponentially(self, tmp_path: Path) -> None:
        """Delays should be: base*2^0, base*2^1, base*2^2, ..."""
        prompt = tmp_path / "prompt.md"
        prompt.write_text("test")

        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt, id="phase-01"),),
            logs_dir=tmp_path / "logs",
            state_dir=tmp_path / "state",
            iteration_delay_seconds=0,
            max_consecutive_errors=4,
            max_iterations=5,
            retry_base_delay_seconds=1.0,
            retry_max_delay_seconds=60.0,
            health_check_interval_seconds=99999,
        )

        # Backend fails 3 times, then succeeds with signal
        backend = BackendMother.fake_with_responses(
            [
                ("error 1", 1),
                ("error 2", 1),
                ("error 3", 1),
                ("PHASE_COMPLETE", 0),
            ]
        )
        state_manager = FakeStateManager()

        sleep_calls: list[float] = []

        # Use a sleep that actually yields but records the delay
        _original_sleep = __import__("asyncio").sleep

        async def recording_sleep(delay: float) -> None:
            sleep_calls.append(delay)
            # Actually yield control but with minimal delay
            await _original_sleep(0)

        with patch("ralph.app.orchestrator.asyncio.sleep", side_effect=recording_sleep):
            orchestrator = Orchestrator(
                config=config,
                backend=backend,
                state_manager=state_manager,
            )
            await orchestrator.run()

        # Should have backoff delays: 1.0, 2.0, 4.0 (after errors 1, 2, 3)
        # Filter out health check sleeps (99999) and zero delays
        retry_delays = [d for d in sleep_calls if 0 < d < 1000]
        assert len(retry_delays) >= 3
        assert retry_delays[0] == 1.0  # base * 2^0
        assert retry_delays[1] == 2.0  # base * 2^1
        assert retry_delays[2] == 4.0  # base * 2^2

    async def test_retry_delay_capped_at_max(self, tmp_path: Path) -> None:
        """Delay should not exceed retry_max_delay_seconds."""
        prompt = tmp_path / "prompt.md"
        prompt.write_text("test")

        config = ConfigMother.config(
            phases=(ConfigMother.phase(prompt=prompt, id="phase-01"),),
            logs_dir=tmp_path / "logs",
            state_dir=tmp_path / "state",
            iteration_delay_seconds=0,
            max_consecutive_errors=10,
            max_iterations=10,
            retry_base_delay_seconds=1.0,
            retry_max_delay_seconds=5.0,
            health_check_interval_seconds=99999,
        )

        # 6 errors → delays would be 1, 2, 4, 8, 16, 32 without cap
        # with cap at 5: 1, 2, 4, 5, 5, 5
        backend = BackendMother.fake_with_responses(
            [
                ("error", 1),
                ("error", 1),
                ("error", 1),
                ("error", 1),
                ("error", 1),
                ("error", 1),
                ("PHASE_COMPLETE", 0),
            ]
        )
        state_manager = FakeStateManager()

        sleep_calls: list[float] = []
        _original_sleep = __import__("asyncio").sleep

        async def recording_sleep(delay: float) -> None:
            sleep_calls.append(delay)
            await _original_sleep(0)

        with patch("ralph.app.orchestrator.asyncio.sleep", side_effect=recording_sleep):
            orchestrator = Orchestrator(
                config=config,
                backend=backend,
                state_manager=state_manager,
            )
            await orchestrator.run()

        # Filter out health check sleeps (99999)
        retry_delays = [d for d in sleep_calls if 0 < d < 1000]
        # None should exceed 5.0
        for delay in retry_delays:
            assert delay <= 5.0
        # The 4th+ should be capped at 5.0
        assert any(d == 5.0 for d in retry_delays)
