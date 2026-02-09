# ADR-011: Conventional Commits and Semantic Versioning

**Status**: Accepted
**Date**: 2026-02-08
**Deciders**: Ralph Genesis Team

## Context

The project needs a consistent commit message format to enable automated changelog generation and predictable version
bumps. Without a convention, commit history is difficult to parse, changelogs must be written manually, and version
numbers are assigned ad hoc. A structured approach to commits and versioning reduces release friction and improves
project communication.

## Decision

Adopt the Conventional Commits specification for all commit messages. Use `commit-and-tag-version` to automate CHANGELOG
generation and semantic version bumps based on commit types (`feat:` triggers minor, `fix:` triggers patch,
`BREAKING CHANGE` triggers major). The single source of truth for the current version is the `.semver` file. The
`.versionrc.js` configuration controls changelog formatting and version file locations.

## Alternatives Considered

| Alternative                                            | Pros                                                                                   | Cons                                                                                                | Verdict      |
|--------------------------------------------------------|----------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------|--------------|
| Manual versioning                                      | Full control, no tooling required                                                      | Error-prone, inconsistent, no automation, changelog written by hand                                 | Rejected     |
| CalVer (Calendar Versioning)                           | Date-based, easy to understand release timeline                                        | Does not communicate breaking vs. non-breaking changes, poor fit for libraries/tools                | Rejected     |
| Git tags only (no version file)                        | Simple, no file to maintain                                                            | No single source of truth in repo, version not available at build time without git, tag can diverge | Rejected     |
| Conventional Commits + commit-and-tag-version (chosen) | Automated changelog, predictable versioning, enforced commit structure, widely adopted | Requires team discipline on commit format, additional tooling in CI                                 | **Accepted** |

## Consequences

### Positive

- Changelog is generated automatically from commit history
- Version bumps are deterministic based on commit types
- Single source of truth (`.semver` file) eliminates version ambiguity
- Commit history becomes a structured, machine-readable record of changes

### Negative

- All contributors must follow the Conventional Commits format, which has a learning curve
- Squash merges or reworded commits can break the automation if not formatted correctly
- Additional tooling dependency (`commit-and-tag-version`) in the release pipeline

### Neutral

- Pre-commit hooks or CI checks can enforce commit message format to reduce human error
- The `.versionrc.js` configuration may need updates as the project's changelog needs evolve

## References

- [.versionrc.js](.versionrc.js)
- [.semver](.semver)
- [CHANGELOG.md](CHANGELOG.md)
