# ADR-009: Backend Mixin for Code Reuse

**Status**: Superseded by [ADR-018](ADR-018-composition-over-inheritance-backends.md)
**Date**: 2026-02-08
**Updated**: 2026-02-09 (v0.4.0 -- async-only unification)
**Superseded**: 2026-02-09 (v0.7.0 -- composition over inheritance)
**Deciders**: Ralph Genesis Team

## Context

Originally, the synchronous `BaseBackend` and the asynchronous `AsyncBaseBackend` shared identical logic for `__init__`,
the `name` property, and `build_command` construction. Duplicating this code across both base classes violated DRY,
increased maintenance burden, and risked divergence. A shared abstraction was needed to keep the common logic in a
single place.

As of v0.4.0, the project has been unified to async-only. The sync `BaseBackend` and `AsyncBaseBackend` were merged into
a single `BaseBackend` (async). The `_BackendMixin` remains valuable as the base for shared initialization, property,
and command-building logic inherited by `BaseBackend`.

## Decision

Extract a `_BackendMixin` class containing the shared initialization, `name` property, and `build_command` logic.
`BaseBackend` inherits from `_BackendMixin`. The mixin contains no `execute` method -- that remains the responsibility
of `BaseBackend`. The underscore prefix signals that the mixin is an internal implementation detail, not part of the
public API.

## Alternatives Considered

| Alternative                      | Pros                                                                                    | Cons                                                                                     | Verdict      |
|----------------------------------|-----------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------|--------------|
| Duplicate code                   | Simple, no abstraction overhead, each class is self-contained                           | Maintenance burden, risk of divergence, violates DRY                                     | Rejected     |
| Composition over inheritance     | Loose coupling, flexible                                                                | Over-engineered for shared init/property logic, adds indirection without clear benefit   | Rejected     |
| _BackendMixin (chosen)           | Single source of truth for shared logic, clean separation of concerns, Pythonic pattern | Additional class in hierarchy, mixin pattern can be unfamiliar to some developers        | **Accepted** |

## Consequences

### Positive

- Shared logic is maintained in exactly one place
- Changes to `__init__`, `name`, or `build_command` automatically apply to all backends
- Clear separation: mixin handles shared setup, `BaseBackend` handles async execution semantics
- Follows established Python mixin conventions

### Negative

- Adds a level to the inheritance hierarchy, which increases cognitive load when tracing method resolution
- Mixin pattern requires discipline -- it should remain focused on shared state/logic and not grow unbounded

### Neutral

- The underscore-prefixed name `_BackendMixin` communicates that it is internal and should not be subclassed directly by
  consumers
- Future shared logic (e.g., logging setup, validation) can be added to the mixin without modifying `BaseBackend`

## References

- [ralph/adapters/backends/_mixin.py](ralph/adapters/backends/_mixin.py)
- [ralph/adapters/backends/base.py](ralph/adapters/backends/base.py)
