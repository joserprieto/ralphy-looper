# ADR-008: Health Check Watchdog Pattern

**Status**: Accepted
**Date**: 2026-02-08
**Deciders**: Ralph Genesis Team

## Context

Backend execution can hang or become unresponsive due to deadlocked processes, network issues, or resource exhaustion.
Without a monitoring mechanism, the orchestrator has no way to detect these failure modes and will wait indefinitely,
leaving the system in an unknown state. A reliable watchdog pattern is needed to detect stalled executions and take
corrective action.

## Decision

Implement a concurrent health check task that monitors the backend heartbeat every 30 seconds. The watchdog runs as an
`asyncio.create_task` alongside the main execution task. If the heartbeat is not received within `timeout * 2`, the
backend is marked as `UNHEALTHY` and the watchdog can abort the orchestration loop. The health status is exposed for
external monitoring systems to query.

## Alternatives Considered

| Alternative                           | Pros                                                                                                        | Cons                                                                           | Verdict      |
|---------------------------------------|-------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------|--------------|
| External watchdog process             | Complete isolation from orchestrator, survives orchestrator crashes                                         | Additional process to manage, complex IPC, deployment overhead                 | Rejected     |
| Signal-based timeout (SIGALRM)        | Simple implementation, OS-level enforcement                                                                 | Unix-only, not compatible with asyncio event loop, one timer at a time         | Rejected     |
| No health monitoring                  | Zero complexity, no additional code                                                                         | Silent hangs, no observability, manual intervention required                   | Rejected     |
| Concurrent health check task (chosen) | Runs in-process with low overhead, integrates naturally with asyncio, configurable intervals and thresholds | Tied to orchestrator process lifecycle, cannot detect orchestrator-level hangs | **Accepted** |

## Consequences

### Positive

- Hung backends are detected automatically within a bounded time window
- Health status is available for external monitoring and alerting integration
- Configurable thresholds allow tuning per deployment environment
- Natural fit with the asyncio concurrency model adopted in ADR-007

### Negative

- Watchdog cannot detect issues if the orchestrator process itself hangs or crashes
- Adds complexity to the orchestration loop with concurrent task management
- False positives possible if heartbeat interval is too aggressive relative to system load

### Neutral

- Health check interval (30s) and timeout multiplier (2x) are initial defaults that may need tuning based on production
  observations
- Watchdog pattern is well-understood in distributed systems and aligns with industry practices

## References

- [ralph/app/orchestrator.py](ralph/app/orchestrator.py)
