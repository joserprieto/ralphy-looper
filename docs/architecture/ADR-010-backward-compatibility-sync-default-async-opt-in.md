# ADR-010: Backward Compatibility -- Sync Default, Async Opt-in

**Status**: Accepted
**Date**: 2026-02-08
**Deciders**: Ralph Genesis Team

## Context

The existing synchronous API (`Orchestrator`) and its accompanying test suite must continue working without modification. Async orchestration capabilities (ADR-007) are additive and should not alter the behavior, interface, or defaults of the current sync path. Users who have integrated with the sync API should experience zero breaking changes.

## Decision

Keep the synchronous `Orchestrator` as the default execution mode. Introduce `AsyncOrchestrator` as an opt-in alternative, activated via the `--async-mode` CLI flag. No behavior changes are made to the sync path. The sync and async orchestrators share the same configuration model and backend registry but differ in execution semantics. The CLI defaults to sync mode when no flag is provided.

## Alternatives Considered

| Alternative | Pros | Cons | Verdict |
|---|---|---|---|
| Replace sync with async entirely | Single code path, no dual maintenance | Breaking change for all existing users and integrations, forces async adoption | Rejected |
| Async-only with sync wrapper | One underlying implementation, sync API preserved via wrapper | Wrapper adds complexity, potential subtle behavior differences, masks true execution model | Rejected |
| Feature flag in config file | Persistent preference, no CLI flag needed each time | Implicit behavior change, harder to reason about per-invocation, config drift risk | Rejected |
| Sync default, async opt-in via CLI flag (chosen) | Zero breaking changes, explicit per-invocation choice, clear migration path | Two code paths to maintain, users must know about the flag to use async | **Accepted** |

## Consequences

### Positive
- Existing users and CI pipelines continue working without any changes
- Async adoption is a conscious, explicit decision per invocation
- Test suites for the sync path remain valid and unmodified
- Provides a gradual migration path from sync to async

### Negative
- Two orchestration code paths must be maintained and tested
- New features must be considered for both sync and async implementations
- Documentation must clearly explain when and why to use `--async-mode`

### Neutral
- Once async proves stable in production, a future ADR may propose making it the default
- The `--async-mode` flag naming follows CLI conventions and is self-documenting

## References

- [ralph/app/orchestrator.py](ralph/app/orchestrator.py)
- [ralph/app/async_orchestrator.py](ralph/app/async_orchestrator.py)
- [ralph/adapters/cli/typer_app.py](ralph/adapters/cli/typer_app.py)
