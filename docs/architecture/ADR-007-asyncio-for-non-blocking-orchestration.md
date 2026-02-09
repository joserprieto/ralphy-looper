# ADR-007: Asyncio for Non-blocking Orchestration

**Status**: Accepted
**Date**: 2026-02-08
**Deciders**: Ralph Genesis Team

## Context

Synchronous `subprocess.run` blocks the event loop, preventing health checks and status updates during backend
execution. When a backend process takes minutes (or longer) to complete, the orchestrator cannot perform any concurrent
work such as responding to health probes, updating execution status, or handling graceful shutdown signals. This makes
the system unresponsive during the most critical phase of its operation.

## Decision

Use `asyncio.create_subprocess_exec` for asynchronous backend execution and `asyncio.create_task` for concurrent health
monitoring. The async orchestrator runs backend processes without blocking the event loop, enabling parallel tasks such
as health checks, status reporting, and timeout enforcement to execute concurrently alongside the main backend execution
pipeline.

## Alternatives Considered

| Alternative      | Pros                                                                                    | Cons                                                                                  | Verdict      |
|------------------|-----------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------|--------------|
| Threading        | Familiar API, works with existing sync code                                             | GIL limits true parallelism, complex shared state, harder to reason about concurrency | Rejected     |
| Multiprocessing  | True parallelism, bypasses GIL                                                          | High overhead for process creation, complex IPC, overkill for I/O-bound orchestration | Rejected     |
| Trio             | Stricter structured concurrency, excellent error handling                               | Smaller ecosystem, additional dependency, team less familiar                          | Rejected     |
| Asyncio (chosen) | Standard library, excellent subprocess support, large ecosystem, native to Python 3.10+ | Requires async/await throughout call chain, viral async propagation                   | **Accepted** |

## Consequences

### Positive

- Health checks and status updates run concurrently with backend execution
- Graceful shutdown and timeout enforcement become straightforward
- Native Python standard library — no additional dependencies
- Well-understood concurrency model with broad community support

### Negative

- Async/await propagates through the call chain, requiring all interfaces to be async
- Debugging async code can be more complex than synchronous equivalents

### Neutral

- Team needs to be familiar with asyncio patterns and pitfalls (e.g., task cancellation, exception handling in tasks)
- Testing requires `pytest-asyncio` or equivalent async test infrastructure

## References

- [ralph/app/orchestrator.py](ralph/app/orchestrator.py)
- [ralph/adapters/backends/base.py](ralph/adapters/backends/base.py)
