# ADR-012: CI/CD with Automatic Issue Creation/Closure

**Status**: Accepted
**Date**: 2026-02-08
**Deciders**: Ralph Genesis Team

## Context

CI failures need systematic tracking and resolution. When a CI pipeline fails, the relevant error context is often
buried in build logs that developers must manually inspect. Without structured tracking, failures can be missed,
duplicated, or left unresolved. Automating the creation and closure of failure-related issues ensures accountability and
reduces the time between failure detection and resolution.

## Decision

Implement GitHub Actions CI with parallel jobs for linting, type checking, and testing. On failure, automatically create
a GitHub issue containing the error output, job context, and a link to the failed run. On subsequent success of the same
workflow, automatically close any open failure issues that match the workflow/branch. Helper scripts in
`.github/scripts/` handle issue creation and closure logic.

## Alternatives Considered

| Alternative                                              | Pros                                                                                                        | Cons                                                                                       | Verdict      |
|----------------------------------------------------------|-------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------|--------------|
| Manual issue tracking                                    | Simple, no automation to maintain                                                                           | Failures missed, delayed response, inconsistent tracking, developer overhead               | Rejected     |
| External CI (Jenkins/CircleCI)                           | Mature platforms, extensive plugin ecosystems                                                               | Additional infrastructure to manage, less integrated with GitHub issues and PRs, cost      | Rejected     |
| No issue automation (CI only)                            | Simpler CI configuration, fewer moving parts                                                                | Failures only visible in CI dashboard, no persistent tracking, no accountability trail     | Rejected     |
| GitHub Actions with auto issue creation/closure (chosen) | Tight GitHub integration, parallel jobs, failure context captured in issues, automatic lifecycle management | Vendor lock-in to GitHub Actions, scripting complexity for issue matching, API rate limits | **Accepted** |

## Consequences

### Positive

- CI failures are automatically tracked as GitHub issues with full error context
- Resolved failures are automatically closed, keeping the issue tracker clean
- Parallel lint/typecheck/test jobs provide fast feedback and clear failure isolation
- Failure issues include actionable information (error output, run link, job name)

### Negative

- Issue creation/closure scripts add maintenance surface area
- GitHub API rate limits could affect automation during high-frequency push events
- Automatic issue closure relies on accurate matching logic; false closures are possible

### Neutral

- Issue labels and titles follow a convention to enable matching between failure and resolution
- The automation pattern can be extended to other workflows (e.g., deployment failures, dependency updates)

## References

- [.github/workflows/ci.yml](.github/workflows/ci.yml)
- [.github/scripts/](.github/scripts/)
