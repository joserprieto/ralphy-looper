# Testing Conventions

This document describes the testing strategy for **ralph-orchestrator**. All contributors must follow these conventions.
See [ADR-014](../architecture/adr-014-testing-strategy.md) for the architectural decision behind this strategy.

## Testing Pyramid

```text
                    /\
                   /  \         Smoke manual (real agent)
                  / 1-2\        -> make smoke/real (pre-release, NOT in CI)
                 /------\
                /        \      E2E mocked (shell scripts as backend)
               /  10-15   \    -> Deterministic, fast, CI-friendly
              /------------\
             /              \   Integration tests
            /    20-30       \  -> Real components connected
           /------------------\
          /                    \ Unit tests
         /      100-150         \-> Isolated logic, mothers+fakers
        /------------------------\
```

## Test Levels

| Level | What it tests | Backend | Deterministic | In CI | Speed | Directory |
|-------|--------------|---------|:-------------:|:-----:|:-----:|-----------|
| Unit | Isolated logic | FakeBackend (Mother) | Yes | Yes | <1s | `tests/unit/` |
| Integration | Connected components | FakeBackend | Yes | Yes | <5s | `tests/integration/` |
| Contract | Port compliance | Stubs | Yes | Yes | <2s | `tests/contract/` |
| E2E (mocked) | Full pipeline | Shell script | Yes | Yes | <10s | `tests/e2e/` |
| Smoke (CI) | Import, CLI help, init | None | Yes | Yes | <3s | `tests/smoke/` |
| Smoke (real) | Real pipeline | Real agent | **No** | **No** | 30-300s | Manual |

## Running Tests

```bash
make test              # All tests (unit + integration + contract + smoke + e2e)
make test/unit         # Unit tests only
make test/integration  # Integration tests only
make test/contract     # Contract tests
make test/smoke        # Smoke tests
make test/e2e          # E2E tests with mock backends
make test/cov          # Tests with coverage report
make qa                # lint + typecheck + test
```

## Test Principles

### TDD Mandatory

Write tests **before** implementation. The workflow is:

1. Write a failing test
2. Implement the minimum code to make it pass
3. Refactor while keeping tests green

### Use Test Mothers

All tests must use test mothers (in `tests/mothers/`) for object creation. Mothers use the Faker library for randomized
defaults with the None-as-sentinel pattern.

```python
from tests.mothers.config_mother import ConfigMother
from tests.mothers.backend_mother import BackendMother

config = ConfigMother.create()           # Random defaults
config = ConfigMother.create(max_iterations=5)  # Override specific fields
backend = BackendMother.fake()           # FakeBackend with random config
```

### Mock at Port Boundaries

Mock external dependencies at port boundaries, not implementation details. Use FakeBackend (which implements BackendPort)
instead of mocking subprocess internals.

### No External Dependencies in CI

No test in CI should depend on external services (APIs, network, real LLM backends). All CI tests must be deterministic
and reproducible.

## E2E Tests with Mock Backends

E2E tests use **real shell scripts** as backends, exercising the full pipeline:

```
YAML config -> CLI -> Orchestrator -> subprocess(shell script) -> signal detection -> state -> exit code
```

### Mock Backend Scripts

Located in `tests/e2e/mock_backends/`:

| Script | Behavior |
|--------|----------|
| `success.sh` | Outputs `PHASE_COMPLETE`, exits 0 |
| `loop_complete.sh` | Outputs `LOOP_COMPLETE`, exits 0 |
| `error.sh` | Outputs error to stderr, exits 1 |
| `timeout.sh` | Sleeps indefinitely (tests timeout handling) |
| `multi_phase.sh` | Outputs `PHASE_COMPLETE` or `LOOP_COMPLETE` based on phase |
| `flaky.sh` | Fails N times, then succeeds (tests retry) |

### What E2E Tests Cover

- Real YAML configuration parsing
- CLI argument processing
- Real subprocess creation with `asyncio.create_subprocess_exec`
- Signal detection from stdout (`PHASE_COMPLETE`, `LOOP_COMPLETE`)
- State persistence to disk (`state.json`)
- Exit code propagation

### What E2E Tests Do NOT Cover

- Actual LLM behavior (by design — we test our orchestrator, not the agent)
- LLM output format changes (mitigated by manual `make smoke/real` pre-release)

## Manual Smoke Tests (Pre-Release)

Before each release, run manual smoke tests with a real agent:

```bash
# Not automated — run manually before tagging a release
ralph init /tmp/test-smoke
ralph run /tmp/test-smoke/ralph.yaml --dry-run
ralph status /tmp/test-smoke/ralph.yaml
ralph reset /tmp/test-smoke/ralph.yaml --force
```

These tests verify end-to-end integration with a real LLM but are not part of CI because they are non-deterministic,
costly, and rate-limited.

## async Test Conventions

All tests use `asyncio_mode = "auto"` (configured in `pyproject.toml`). This means:

- Use `async def test_*` for async tests — no `@pytest.mark.asyncio` decorator needed
- Use `def test_*` for synchronous tests
- Fixtures can be `async def` as well

## File Naming

| Test level | Pattern | Example |
|-----------|---------|---------|
| Unit | `tests/unit/test_<module>.py` | `test_orchestrator.py` |
| Integration | `tests/integration/test_<component>.py` | `test_backends.py` |
| Contract | `tests/contract/test_<port>_contracts.py` | `test_backend_contracts.py` |
| E2E | `tests/e2e/test_e2e_<scenario>.py` | `test_e2e_happy_path.py` |
| Smoke | `tests/smoke/test_smoke.py` | `test_smoke.py` |
