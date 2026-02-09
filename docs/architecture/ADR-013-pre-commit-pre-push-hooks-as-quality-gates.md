# ADR-013: Pre-commit/Pre-push Hooks as Quality Gates

**Status**: Accepted
**Date**: 2026-02-08
**Deciders**: Ralph Genesis Team

## Context

Catching code quality issues before they reach CI reduces feedback loop time, avoids wasted CI minutes, and prevents
known-bad code from entering the repository history. Developers benefit from immediate local feedback on formatting,
linting, and test failures. The quality checks enforced locally should mirror those in CI to avoid "works on my machine"
discrepancies.

## Decision

Use the `pre-commit` framework to manage Git hooks. Pre-commit hooks run `ruff` for linting and formatting checks.
Pre-push hooks run the full QA suite (`make qa/pre-push`) including linting, type checking, and tests. The hooks enforce
the same checks as the CI pipeline, ensuring parity between local development and remote validation.

## Alternatives Considered

| Alternative                          | Pros                                                                                        | Cons                                                                                        | Verdict      |
|--------------------------------------|---------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------|--------------|
| Husky (Node.js)                      | Popular in JS ecosystem, simple config                                                      | Requires Node.js runtime, not idiomatic for Python projects, additional toolchain           | Rejected     |
| Manual checks (developer discipline) | No tooling overhead, no setup required                                                      | Inconsistent enforcement, relies on human memory, issues caught late in CI                  | Rejected     |
| Only CI (no local hooks)             | Simpler local setup, no hook installation step                                              | Slower feedback loop, wasted CI minutes on trivially broken commits, bad commits in history | Rejected     |
| pre-commit framework (chosen)        | Python-native, large hook ecosystem, declarative YAML config, supports multiple hook stages | Requires `pre-commit install` setup step, can slow down commits if hooks are heavy          | **Accepted** |

## Consequences

### Positive

- Code quality issues caught immediately at commit/push time
- CI failures due to lint/format issues are virtually eliminated
- Local and CI checks are consistent, reducing environment-specific surprises
- Pre-commit framework auto-manages hook tool versions and virtual environments

### Negative

- Developers must run `pre-commit install` after cloning the repository
- Heavy pre-push hooks (full test suite) can slow down the push workflow
- Hooks can be bypassed with `--no-verify`, which undermines enforcement

### Neutral

- Hook configuration is version-controlled in `.pre-commit-config.yaml`, making it transparent and auditable
- The `Makefile` provides the same QA targets for manual invocation outside of hooks
- Developers can run `pre-commit run --all-files` to validate the entire codebase on demand

## References

- [.pre-commit-config.yaml](.pre-commit-config.yaml)
- [Makefile](Makefile)
