# ADR-009: Backend Mixin for Sync/Async Code Reuse

**Status**: Accepted
**Date**: 2026-02-08
**Deciders**: Ralph Genesis Team

## Context

The synchronous `BaseBackend` and the asynchronous `AsyncBaseBackend` share identical logic for `__init__`, the `name` property, and `build_command` construction. Duplicating this code across both base classes violates DRY, increases maintenance burden, and risks divergence when one class is updated but the other is not. A shared abstraction is needed to keep the common logic in a single place.

## Decision

Extract a `_BackendMixin` class containing the shared initialization, `name` property, and `build_command` logic. Both `BaseBackend` and `AsyncBaseBackend` inherit from `_BackendMixin`. The mixin contains no `execute` method — that remains the responsibility of each base class (synchronous `execute` vs. asynchronous `async execute`). The underscore prefix signals that the mixin is an internal implementation detail, not part of the public API.

## Alternatives Considered

| Alternative | Pros | Cons | Verdict |
|---|---|---|---|
| Duplicate code | Simple, no abstraction overhead, each class is self-contained | Maintenance burden, risk of divergence, violates DRY | Rejected |
| Single base with both sync and async execute | One class to maintain, no duplication | Confusing API surface, callers must know which method to call, violates single responsibility | Rejected |
| Composition over inheritance | Loose coupling, flexible | Over-engineered for shared init/property logic, adds indirection without clear benefit | Rejected |
| _BackendMixin (chosen) | Single source of truth for shared logic, clean separation of sync/async execute, Pythonic mixin pattern | Additional class in hierarchy, mixin pattern can be unfamiliar to some developers | **Accepted** |

## Consequences

### Positive
- Shared logic is maintained in exactly one place
- Changes to `__init__`, `name`, or `build_command` automatically apply to both sync and async backends
- Clear separation: mixin handles shared setup, base classes handle execution semantics
- Follows established Python mixin conventions

### Negative
- Adds a level to the inheritance hierarchy, which increases cognitive load when tracing method resolution
- Mixin pattern requires discipline — it should remain focused on shared state/logic and not grow unbounded

### Neutral
- The underscore-prefixed name `_BackendMixin` communicates that it is internal and should not be subclassed directly by consumers
- Future shared logic (e.g., logging setup, validation) can be added to the mixin without modifying the base classes

## References

- [ralph/adapters/backends/_mixin.py](ralph/adapters/backends/_mixin.py)
- [ralph/adapters/backends/base.py](ralph/adapters/backends/base.py)
- [ralph/adapters/backends/async_base.py](ralph/adapters/backends/async_base.py)
