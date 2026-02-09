# ADR-016: Phase Verification Agents — Multi-Agent Consensus

**Status**: Proposed
**Date**: 2026-02-09
**Deciders**: Ralph Genesis Team

## Context

Ralph's phase completion relies on signal detection: when the execution backend emits `PHASE_COMPLETE`, the orchestrator
advances to the next phase. In practice, LLM backends sometimes emit the completion signal **prematurely** — before all
task requirements are fulfilled. This "premature signal" problem is a fundamental limitation of self-verification: the
same agent that performs the work also decides when it is done, introducing **confirmation bias**.

Manual verification defeats the purpose of automated orchestration. Deterministic script-based checks (e.g., running
test suites) catch syntax and runtime errors but cannot verify **semantic** correctness — whether the implementation
actually satisfies the requirements described in the prompt.

The solution requires independent verification by agents that did not perform the original work, running concurrently
to minimize latency impact on the orchestration loop.

## Decision

Introduce a **Phase Verification Agents** system with the following components:

### VerificationPort Contract

A new port in `ralph/ports/` defining the verification interface:

```python
class VerificationPort(Protocol):
    async def verify(self, phase: PhaseConfig, output: str) -> VerificationResult: ...

@dataclass
class VerificationResult:
    passed: bool
    reason: str
    details: list[str]
```

Each verifier receives the phase configuration (including the prompt) and the execution output, returning a structured
result with pass/fail, a human-readable reason, and actionable details.

### Multi-Agent Concurrent Verification

After `PHASE_COMPLETE` is detected, the orchestrator launches **N verification agents** concurrently using
`asyncio.gather()`. Each verifier runs independently against the same phase output.

```python
results = await asyncio.gather(
    verifier_1.verify(phase, output),
    verifier_2.verify(phase, output),
    ...
    verifier_n.verify(phase, output),
)
```

This enables the "committee review" pattern: execute with one backend (e.g., Claude), verify with N others
(e.g., Gemini + Codex). Cross-model verification eliminates the single-model confirmation bias.

![Verification Flow](../diagrams/verification-flow.svg)
*Figure 1: Phase verification flow — from signal detection through consensus to Phase N+1 or feedback retry.*

### Consensus Strategies

Results are aggregated using a configurable `min_pass` threshold:

| Strategy     | `min_pass` equivalent  | Use case                           |
|--------------|------------------------|------------------------------------|
| `all`        | `N` (all verifiers)    | Maximum rigor, critical phases     |
| `majority`   | `floor(N/2) + 1`       | Balanced, requires odd N           |
| `any`        | `1`                    | Fast, lenient phases               |
| `min_pass: K`| `K` (explicit)         | Full control over threshold        |

Named shorthands (`all`, `majority`, `any`) are syntactic sugar for `min_pass` values. Configuration-time validation
rejects `majority` when the number of backends is even, preventing ambiguous tie scenarios.

### Feedback Loop on KO

When consensus fails (fewer than `min_pass` verifiers pass), the orchestrator re-runs the phase with enriched context:

1. The **original phase prompt** is preserved.
2. **Verification feedback** from each *failing* verifier is appended — including the `reason` and `details` fields.
3. Passing verifiers' feedback is omitted to avoid noise.

This gives the execution agent actionable context: what is missing, what needs fixing, without repeating work that
already passed verification.

After `max_verification_retries` failures, the orchestrator aborts with a full verification report
(configurable via `on_verification_failure: "retry" | "abort"`).

### Per-Phase Configuration

Verification can be enabled globally (`orchestrator.verify_phases: true`) and overridden per phase. Each phase can
specify its own `verification_backends`, `verification_prompt`, `verification_consensus`, and `min_pass`.

```yaml
orchestrator:
  verify_phases: true
  verification_backends: ["claude", "gemini", "codex"]
  verification_consensus: "majority"
  max_verification_retries: 2

phases:
  - id: "phase-01"
    verify: true
    verification_backends: ["gemini"]        # single verifier override
    verification_consensus: "all"            # with 1 backend, all = any
  - id: "phase-02"
    verify: true
    min_pass: 2                              # explicit threshold
  - id: "phase-03"
    verify: false                            # skip for polish phase
```

### Architecture

The verification system follows the existing Hexagonal (Ports & Adapters) pattern:

- **Port**: `VerificationPort` in `ralph/ports/`
- **Adapters**: `ClaudeVerifier`, `GeminiVerifier` (and future verifiers) in `ralph/adapters/`
- **Core**: The `Orchestrator` depends only on the port abstraction

![Verification Architecture](../diagrams/verification-architecture.svg)
*Figure 2: Hexagonal architecture with VerificationPort (dashed border = new v0.6.0 elements).*

## Alternatives Considered

| Alternative                                | Pros                                                          | Cons                                                                      | Verdict  |
|--------------------------------------------|---------------------------------------------------------------|---------------------------------------------------------------------------|----------|
| Multi-agent consensus verification (chosen)| Eliminates confirmation bias, concurrent execution, flexible consensus | Increased API costs (N verifications per phase), configuration complexity | **Chosen** |
| Single-agent self-verification             | Simple, no additional API calls                               | Confirmation bias — same model validates its own work                    | Rejected |
| Deterministic script-based checks          | Fast, reliable, no LLM costs                                  | Cannot verify semantic correctness, only syntactic/runtime                | Rejected |
| Sequential verification (one after another)| Simpler implementation, early exit on first failure            | Latency scales linearly with N verifiers, unacceptable for >2 verifiers  | Rejected |
| Fixed consensus (always "all")             | Simplest consensus logic                                      | Inflexible — all-or-nothing inappropriate for lenient phases              | Rejected |

## Consequences

### Positive

- Eliminates the "premature signal" problem through independent cross-model verification.
- Concurrent verification via `asyncio.gather()` minimizes latency — N verifiers run in parallel.
- Configurable consensus strategies allow tuning rigor per phase (strict for critical phases, lenient for polish).
- The feedback loop gives execution agents actionable context for fixing verification failures.
- Per-phase configuration enables mixed verification strategies within a single orchestration run.
- Follows existing Hexagonal architecture — new port + adapters, no changes to core abstractions.

### Negative

- Increased API costs proportional to the number of verification backends per phase.
- Configuration complexity increases (new fields: `verify_phases`, `verification_backends`, `verification_consensus`,
  `on_verification_failure`, `max_verification_retries`, per-phase overrides).
- The `majority` strategy requires an odd number of backends, which may confuse users.

### Neutral

- Verification is opt-in (`verify_phases: false` by default) — existing configurations are unaffected.
- The `--skip-verification` CLI flag provides an escape hatch for development and CI.
- Verification results are logged alongside iteration logs for debugging and auditability.

## References

- [ADR-001](adr-001-hexagonal-architecture.md) — Hexagonal Architecture (Ports & Adapters)
- [ADR-005](adr-005-signal-based-completion-detection.md) — Signal-based Phase/Loop Completion Detection
- [ADR-007](adr-007-testing-mothers.md) — Testing Mothers (for `FakeVerifier` test doubles)
- [Phase Verification Guide](../verification.md) — User-facing documentation
- [Verification Flow Diagram](../diagrams/verification-flow.svg)
- [Verification Architecture Diagram](../diagrams/verification-architecture.svg)
- [Consensus Strategies Diagram](../diagrams/verification-consensus.svg)
