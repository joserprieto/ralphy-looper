# Phase Verification Guide

Multi-agent verification for phase completion — introduced in Ralph v0.6.0.

---

## Table of Contents

1. [Overview](#1-overview)
2. [Quick Start](#2-quick-start)
3. [How Verification Works](#3-how-verification-works)
4. [Configuration](#4-configuration)
5. [Consensus Strategies](#5-consensus-strategies)
6. [Verification Prompts](#6-verification-prompts)
7. [Feedback Loop](#7-feedback-loop)
8. [CLI Options](#8-cli-options)
9. [Examples](#9-examples)
10. [Troubleshooting](#10-troubleshooting)

---

## 1. Overview

Ralph's phase completion relies on signal detection: when the execution backend emits `PHASE_COMPLETE`, the orchestrator
advances to the next phase. However, LLM backends can emit this signal **prematurely** — before all task requirements
are fulfilled.

Phase Verification Agents solve this by introducing **independent, concurrent verification** after each phase completes.
One or more verification agents (potentially different models) review the phase output and vote on whether the work
actually satisfies the requirements. A configurable **consensus strategy** determines whether the phase passes or fails.

On failure, the execution agent receives **targeted feedback** from the failing verifiers, describing exactly what is
missing or incorrect — enabling focused remediation without repeating work that already passed.

![Verification Flow](diagrams/verification-flow.svg)
*Figure 1: Phase verification flow — from signal detection through consensus to Phase N+1 or feedback retry.*

---

## 2. Quick Start

Add three lines to your existing `ralph.yaml` to enable verification:

```yaml
orchestrator:
  verify_phases: true
  verification_backends: ["claude", "gemini"]
```

This enables verification for all phases using Claude and Gemini as concurrent verifiers with the default consensus
strategy (`all` — both must pass).

---

## 3. How Verification Works

The verification process runs automatically after each phase signals completion:

1. **Phase Execute** — The execution backend runs the phase prompt as normal.
2. **Signal Detection** — Ralph detects `PHASE_COMPLETE` in the backend output.
3. **Verification Launch** — N verification agents are launched concurrently via `asyncio.gather()`.
4. **Independent Review** — Each verifier independently evaluates the phase output against the phase prompt.
5. **Consensus Check** — Results are aggregated using the configured consensus strategy.
6. **Pass → Advance** — If consensus passes, the orchestrator advances to the next phase.
7. **Fail → Feedback** — If consensus fails, the orchestrator re-runs the phase with feedback from failing verifiers.
8. **Retry Limit** — After `max_verification_retries` failures, the orchestrator aborts with a report.

Each verifier returns a structured `VerificationResult`:

```python
@dataclass
class VerificationResult:
    passed: bool        # Whether the verifier considers the phase complete
    reason: str         # Human-readable summary (e.g., "Missing unit tests for auth module")
    details: list[str]  # Actionable items (e.g., ["Add test for login()", "Handle 401 response"])
```

---

## 4. Configuration

### Global settings

These settings apply to all phases unless overridden per phase.

| Field                          | Type       | Default   | Description                                                 |
|--------------------------------|------------|-----------|-------------------------------------------------------------|
| `verify_phases`                | `bool`     | `false`   | Enable phase verification globally                          |
| `verification_backends`        | `list[str]`| `[]`      | Backend names to use as verifiers (e.g., `["claude", "gemini"]`) |
| `verification_consensus`       | `str`      | `"all"`   | Consensus strategy: `"all"`, `"majority"`, or `"any"`       |
| `on_verification_failure`      | `str`      | `"retry"` | Action on failure: `"retry"` (re-run with feedback) or `"abort"` |
| `max_verification_retries`     | `int`      | `2`       | Maximum re-run attempts before aborting                     |

### Per-phase overrides

Each phase can override the global verification settings.

| Field                          | Type       | Default         | Description                                                |
|--------------------------------|------------|-----------------|------------------------------------------------------------|
| `verify`                       | `bool`     | (global setting)| Enable/disable verification for this specific phase        |
| `verification_backends`        | `list[str]`| (global setting)| Override verifier backends for this phase                  |
| `verification_prompt`          | `str`      | (auto-generated)| Path to a custom verification prompt file                  |
| `verification_consensus`       | `str`      | (global setting)| Override consensus strategy for this phase                 |
| `min_pass`                     | `int`      | (from consensus)| Explicit minimum number of verifiers that must pass        |

### Full YAML reference

```yaml
# Metadata
version: "1.0.0"

project:
  name: "my-verified-project"
  description: "Project with phase verification"

orchestrator:
  max_iterations: 50
  phase_completion_signal: "PHASE_COMPLETE"

  # --- Verification settings (v0.6.0) ---
  verify_phases: true                                    # Enable verification globally
  verification_backends: ["claude", "gemini", "codex"]   # 3 verifiers (odd for majority)
  verification_consensus: "majority"                     # 2 of 3 must pass
  on_verification_failure: "retry"                       # Re-run phase with feedback
  max_verification_retries: 2                            # Abort after 2 failed retries

backend:
  name: "claude"

phases:
  - id: "phase-01"
    name: "Scaffolding"
    prompt: "prompts/phase-01.md"
    verify: true
    verification_prompt: "prompts/verify-phase-01.md"    # Custom verification prompt
    verification_backends: ["gemini"]                     # Single verifier override
    verification_consensus: "all"                         # With 1 backend, all = any

  - id: "phase-02"
    name: "Core Logic"
    prompt: "prompts/phase-02.md"
    verify: true
    verification_backends: ["claude", "gemini"]           # 2 verifiers
    min_pass: 2                                           # Both must pass (explicit)

  - id: "phase-03"
    name: "Polish"
    prompt: "prompts/phase-03.md"
    verify: false                                         # Skip verification for polish
```

---

## 5. Consensus Strategies

The consensus strategy determines how many verifiers must pass for the phase to be considered verified.

![Consensus Strategies](diagrams/verification-consensus.svg)
*Figure 2: Visual comparison of the four consensus strategies with 3 verifiers.*

### Strategy mapping

| Strategy       | `min_pass` equivalent        | Behavior                                      |
|----------------|------------------------------|-----------------------------------------------|
| `all`          | `N` (total verifiers)        | Unanimous — every verifier must pass           |
| `majority`     | `floor(N/2) + 1`            | More than half must pass                       |
| `any`          | `1`                          | At least one verifier must pass                |
| `min_pass: K`  | `K` (explicit value)         | Exactly K verifiers must pass                  |

### Notes on `majority`

The `majority` strategy requires an **odd number** of verification backends. With an even number, Ralph raises a
configuration error at startup to prevent ambiguous tie scenarios.

Examples:

- 3 backends → `min_pass = 2` (floor(3/2) + 1 = 2)
- 5 backends → `min_pass = 3` (floor(5/2) + 1 = 3)
- 2 backends → **configuration error** (use `all` or `min_pass: 2` instead)

---

## 6. Verification Prompts

### Auto-generated prompts

By default, Ralph auto-generates a verification prompt from the phase prompt. The auto-generated prompt instructs
the verifier to:

1. Review the phase requirements from the original prompt.
2. Check the execution output for evidence that each requirement was fulfilled.
3. Return a structured `VerificationResult` with pass/fail, reason, and details.

### Custom prompts

For fine-grained control, specify a custom verification prompt per phase:

```yaml
phases:
  - id: "phase-02"
    prompt: "prompts/phase-02.md"
    verify: true
    verification_prompt: "prompts/verify-phase-02.md"
```

Custom verification prompts should instruct the verifier what to check and how to report results. The verifier receives
both the prompt and the phase execution output as context.

---

## 7. Feedback Loop

When consensus fails, the execution agent receives structured feedback to guide remediation.

### VerificationResult structure

Each failing verifier produces a `VerificationResult`:

```
VerificationResult:
  passed: false
  reason: "Missing unit tests for the authentication module"
  details:
    - "No test file found for login() function"
    - "Token refresh logic has no test coverage"
    - "Error handling for invalid credentials is untested"
```

### What the execution agent receives

On re-run, the execution agent receives:

1. **Original phase prompt** — The full phase requirements (unchanged).
2. **Verification feedback** — Appended below the prompt, containing:
   - Per-verifier: `reason` and `details` from each **failing** verifier.
   - Passing verifiers' feedback is omitted to reduce noise.

This approach ensures the agent knows both what the goal is (original prompt) and what specifically needs fixing
(verification feedback), without repeating already-completed work.

---

## 8. CLI Options

| Option                  | Default | Description                                    |
|-------------------------|---------|------------------------------------------------|
| `--skip-verification`   | (off)   | Skip all phase verification (overrides config) |

```bash
# Run with verification as configured
ralph run ralph.yaml

# Skip verification (development, debugging)
ralph run --skip-verification ralph.yaml
```

---

## 9. Examples

### Single verifier

The simplest verification setup — one verifier confirms each phase.

```yaml
orchestrator:
  verify_phases: true
  verification_backends: ["gemini"]
  verification_consensus: "all"      # With 1 backend, "all" = "any"
```

### Multi-agent committee

Three verifiers with majority consensus — the "committee review" pattern.

```yaml
orchestrator:
  verify_phases: true
  verification_backends: ["claude", "gemini", "codex"]
  verification_consensus: "majority"  # 2 of 3 must pass
  max_verification_retries: 2
```

### Per-phase mixed configuration

Different verification strategies for different phase types.

```yaml
orchestrator:
  verify_phases: true
  verification_backends: ["claude", "gemini"]
  verification_consensus: "all"

phases:
  - id: "phase-01"
    name: "Architecture"
    prompt: "prompts/phase-01.md"
    verify: true
    verification_backends: ["claude", "gemini", "codex"]  # Triple-check architecture
    verification_consensus: "all"                          # Unanimous for foundations

  - id: "phase-02"
    name: "Implementation"
    prompt: "prompts/phase-02.md"
    verify: true                                           # Uses global settings (2 verifiers, all)

  - id: "phase-03"
    name: "Polish"
    prompt: "prompts/phase-03.md"
    verify: false                                          # No verification for polish
```

### Strict critical + lenient polish

Maximum rigor for critical phases, fast pass for polish.

```yaml
orchestrator:
  verify_phases: true
  on_verification_failure: "retry"
  max_verification_retries: 3

phases:
  - id: "phase-01"
    name: "Security Module"
    prompt: "prompts/phase-01-security.md"
    verify: true
    verification_backends: ["claude", "gemini", "codex"]
    verification_consensus: "all"                          # All 3 must agree
    max_verification_retries: 5                            # Extra retries for security

  - id: "phase-02"
    name: "Documentation"
    prompt: "prompts/phase-02-docs.md"
    verify: true
    verification_backends: ["gemini"]
    verification_consensus: "any"                          # Lenient for docs
    max_verification_retries: 1
```

---

## 10. Troubleshooting

### Verification always fails

**Symptom:** Every verification attempt fails, even when the phase output looks correct.

**Solution:** Check the verification prompt. The auto-generated prompt may set expectations that are too strict. Try:

- Using a custom `verification_prompt` with explicit, measurable criteria.
- Switching to `verification_consensus: "majority"` or `"any"` for a more lenient threshold.
- Reviewing the iteration logs — verification results are logged per verifier with `reason` and `details`.

---

### Using even number of backends with `majority`

**Symptom:** `Configuration error: majority consensus requires an odd number of verification backends`

**Solution:** The `majority` strategy requires an odd number of backends to prevent tie scenarios. Options:

- Add or remove a backend to get an odd number (1, 3, 5).
- Use `min_pass: N` with an explicit threshold instead of `majority`.
- Use `all` or `any` as the consensus strategy.

---

### Verification timeout

**Symptom:** Verification agents take too long and the orchestrator appears stuck.

**Solution:** Verification agents use the same `backend.timeout_seconds` as execution agents. If your verifications
are timing out:

- Increase `backend.timeout_seconds` in your config.
- Simplify the verification prompt — verifiers should evaluate, not re-implement.
- Reduce the number of verification backends.

---

### Skipping verification during development

**Symptom:** Verification slows down the development feedback loop.

**Solution:** Use the CLI flag to skip verification:

```bash
ralph run --skip-verification ralph.yaml
```

Or disable verification per phase in the config:

```yaml
phases:
  - id: "phase-01"
    verify: false
```

Or disable globally:

```yaml
orchestrator:
  verify_phases: false
```
