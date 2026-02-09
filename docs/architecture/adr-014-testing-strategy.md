# ADR-014: Testing Strategy — Deterministic E2E with Mock Backends

**Status**: Accepted
**Date**: 2026-02-08
**Deciders**: Ralph Genesis Team

## Context

Ralph is an orchestrator that launches LLM subprocesses (Claude, Gemini, Codex) in automated coding loops. This creates
a unique testing challenge:

1. **LLM non-determinism**: The same prompt can produce different outputs across runs.
2. **External dependencies**: Real backends require API keys, network access, and incur costs.
3. **Rate limits**: API providers throttle requests, making test suites unreliable.
4. **Pipeline complexity**: The orchestration pipeline spans YAML config parsing, CLI argument processing, subprocess
   creation, signal detection, state persistence, and exit code propagation.

We need a testing strategy that provides high confidence in pipeline correctness without depending on external services.

## Decision

We adopt a **six-level testing pyramid** with deterministic E2E tests using shell scripts as mock backends.

### Testing Pyramid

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

### Test Levels

| Level | Tests | Backend | Deterministic | In CI | Speed |
|-------|-------|---------|:-------------:|:-----:|:-----:|
| Unit | Isolated logic | FakeBackend (Mother) | Yes | Yes | <1s |
| Integration | Connected components | FakeBackend | Yes | Yes | <5s |
| Contract | Port compliance | Stubs | Yes | Yes | <2s |
| E2E (mocked) | Full pipeline | Shell script (echo/cat) | Yes | Yes | <10s |
| Smoke (CI) | Import, CLI help, init | None | Yes | Yes | <3s |
| Smoke (real) | Real pipeline | Real agent | **No** | **No** | 30-300s |

### E2E with Mock Backends

E2E tests use **real shell scripts** as backends (not Python FakeBackend), exercising the full pipeline:

```
YAML config -> CLI -> Orchestrator -> subprocess(shell script) -> signal detection -> state -> exit code
```

Mock backend scripts simulate specific behaviors:

```bash
#!/bin/bash
# success.sh — Simulates backend completing a phase
echo "Working on task..."
echo "PHASE_COMPLETE"
exit 0
```

```bash
#!/bin/bash
# error.sh — Simulates backend failure
echo "Error: something went wrong" >&2
exit 1
```

**What E2E tests cover**: Real YAML parsing, CLI argument processing, real subprocess creation, signal detection from
stdout, state persistence to disk, exit code propagation.

**What E2E tests do NOT cover**: Actual LLM behavior. This is by design — we test our orchestrator, not the agent.

### Real Agent Tests — Not in CI

Real agent tests (`make smoke/real`) are for manual pre-release validation only. They are excluded from CI because:

1. Not reproducible (LLM non-determinism)
2. Not CI-friendly (API keys, costs, rate limits)
3. 95% of bugs are caught by mocked E2E
4. Failure attribution is ambiguous (our bug vs LLM behavior change)

## Alternatives Considered

| Alternative | Pros | Cons | Verdict |
|---|---|---|---|
| **Mock backend via shell scripts (chosen)** | Deterministic, fast, tests real subprocess pipeline, CI-friendly | Does not detect LLM output format changes | **Selected** |
| E2E with real agents in CI | Tests actual integration | Non-deterministic, costly, fragile, rate-limited | Rejected: violates CI reliability requirements |
| Recorded/replayed LLM responses | Deterministic, realistic output | Maintenance burden, stale recordings, complex setup | Rejected: high maintenance cost for marginal benefit |
| Python mock backend in subprocess | More control than shell scripts | Adds Python runtime dependency in subprocess, slower | Rejected: shell scripts are simpler and faster |

## Consequences

### Positive

- Total determinism in CI — all tests are reproducible.
- Full pipeline coverage via E2E tests (YAML -> subprocess -> state -> exit code).
- Fast test suite — E2E tests complete in under 10 seconds.
- No external dependencies for any CI test level.

### Negative

- Cannot detect changes in real LLM output format or behavior in CI.
- Manual `make smoke/real` requires discipline before releases.

### Neutral

- Shell script mock backends are an additional artifact to maintain (minimal — they are 2-5 lines each).
- Test pyramid documentation serves as onboarding reference for new contributors.

## References

- [docs/conventions/testing.md](../conventions/testing.md) — Full testing conventions for contributors
- [tests/e2e/](../../tests/e2e/) — E2E test directory
- [tests/e2e/mock_backends/](../../tests/e2e/mock_backends/) — Shell script mock backends
