"""
BackendMother — Fake backends for testing.

Provides mock/fake implementations of BackendPort and AsyncBackendPort
that return configurable outputs without executing real commands.
Uses Faker for unique default values.
"""

from __future__ import annotations

from pathlib import Path

from faker import Faker

_fake = Faker()


class FakeBackend:
    """
    Fake sync backend for testing.

    Returns configurable output and exit code without executing real commands.
    Satisfies BackendPort protocol via structural typing.

    Supports per-call responses via the `responses` parameter:
    - responses: list of (output, exit_code) tuples for sequential calls
    - outputs: list of output strings (all with same exit_code)
    - output/exit_code: single default for all calls
    """

    def __init__(
        self,
        *,
        name: str | None = None,
        output: str | None = None,
        exit_code: int = 0,
        outputs: list[str] | None = None,
        responses: list[tuple[str, int]] | None = None,
    ) -> None:
        self._name = name or f"fake-{_fake.slug()}"
        self._default_output = output or _fake.sentence()
        self._exit_code = exit_code
        self._outputs = list(outputs) if outputs else []
        self._responses = list(responses) if responses else []
        self._call_count = 0

    @property
    def name(self) -> str:
        return self._name

    def build_command(self, prompt_file: Path) -> list[str]:
        return ["fake", str(prompt_file)]

    def execute(self, prompt_file: Path, timeout: int) -> tuple[str, int]:
        if self._responses and self._call_count < len(self._responses):
            result = self._responses[self._call_count]
            self._call_count += 1
            return result
        output = (
            self._outputs[self._call_count]
            if self._call_count < len(self._outputs)
            else self._default_output
        )
        self._call_count += 1
        return (output, self._exit_code)

    @property
    def call_count(self) -> int:
        return self._call_count


class FakeAsyncBackend:
    """
    Fake async backend for testing.

    Returns configurable output and exit code without executing real commands.
    Satisfies AsyncBackendPort protocol via structural typing.

    Supports per-call responses via the `responses` parameter.
    """

    def __init__(
        self,
        *,
        name: str | None = None,
        output: str | None = None,
        exit_code: int = 0,
        outputs: list[str] | None = None,
        responses: list[tuple[str, int]] | None = None,
    ) -> None:
        self._name = name or f"fake-async-{_fake.slug()}"
        self._default_output = output or _fake.sentence()
        self._exit_code = exit_code
        self._outputs = list(outputs) if outputs else []
        self._responses = list(responses) if responses else []
        self._call_count = 0

    @property
    def name(self) -> str:
        return self._name

    def build_command(self, prompt_file: Path) -> list[str]:
        return ["fake-async", str(prompt_file)]

    async def execute(self, prompt_file: Path, timeout: int) -> tuple[str, int]:
        if self._responses and self._call_count < len(self._responses):
            result = self._responses[self._call_count]
            self._call_count += 1
            return result
        output = (
            self._outputs[self._call_count]
            if self._call_count < len(self._outputs)
            else self._default_output
        )
        self._call_count += 1
        return (output, self._exit_code)

    @property
    def call_count(self) -> int:
        return self._call_count


class BackendMother:
    """Factory methods for backend test objects."""

    @staticmethod
    def fake(
        *,
        output: str | None = None,
        exit_code: int = 0,
        outputs: list[str] | None = None,
    ) -> FakeBackend:
        """Create a fake sync backend with Faker-generated defaults."""
        return FakeBackend(output=output, exit_code=exit_code, outputs=outputs)

    @staticmethod
    def fake_with_signal(signal: str = "PHASE_COMPLETE") -> FakeBackend:
        """Create a fake backend that outputs a completion signal."""
        return FakeBackend(output=f"output with {signal}")

    @staticmethod
    def fake_with_responses(responses: list[tuple[str, int]]) -> FakeBackend:
        """Create a fake backend with per-call output and exit code."""
        return FakeBackend(responses=responses)

    @staticmethod
    def fake_failing(*, exit_code: int = 1) -> FakeBackend:
        """Create a fake backend that always fails."""
        return FakeBackend(output=_fake.sentence(), exit_code=exit_code)

    @staticmethod
    def fake_async(
        *,
        output: str | None = None,
        exit_code: int = 0,
        outputs: list[str] | None = None,
    ) -> FakeAsyncBackend:
        """Create a fake async backend with Faker-generated defaults."""
        return FakeAsyncBackend(output=output, exit_code=exit_code, outputs=outputs)

    @staticmethod
    def fake_async_with_signal(signal: str = "PHASE_COMPLETE") -> FakeAsyncBackend:
        """Create a fake async backend that outputs a completion signal."""
        return FakeAsyncBackend(output=f"output with {signal}")

    @staticmethod
    def fake_async_with_responses(
        responses: list[tuple[str, int]],
    ) -> FakeAsyncBackend:
        """Create a fake async backend with per-call output and exit code."""
        return FakeAsyncBackend(responses=responses)

    @staticmethod
    def fake_async_failing(*, exit_code: int = 1) -> FakeAsyncBackend:
        """Create a fake async backend that always fails."""
        return FakeAsyncBackend(output=_fake.sentence(), exit_code=exit_code)
