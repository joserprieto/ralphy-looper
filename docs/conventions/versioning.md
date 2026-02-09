# Semantic Versioning Strategy

This project follows [Semantic Versioning 2.0.0](https://semver.org/) (SemVer). The version number communicates the
nature of changes to consumers of the ralph-orchestrator API and CLI.

## Version Format

```text
MAJOR.MINOR.PATCH[-PRERELEASE][+BUILD]
```

### SemVer Rules

| Component | When to Increment                       | Example            |
|-----------|-----------------------------------------|--------------------|
| **MAJOR** | Incompatible API or CLI changes         | `1.0.0` -> `2.0.0` |
| **MINOR** | New functionality, backwards-compatible | `1.0.0` -> `1.1.0` |
| **PATCH** | Backwards-compatible bug fixes          | `1.0.0` -> `1.0.1` |

When incrementing:

- **MAJOR** resets MINOR and PATCH to 0.
- **MINOR** resets PATCH to 0.
- **PATCH** increments independently.

## Single Source of Truth

The `.semver` file at the repository root is the single source of truth for the current version:

```text
0.3.0
```

This file contains only the version string with no prefix, no quotes, and a trailing newline.

## Bump Files

When the version changes, the following files must be updated in sync:

| File                | Field                 | Example                 |
|---------------------|-----------------------|-------------------------|
| `.semver`           | Entire file content   | `0.4.0`                 |
| `pyproject.toml`    | `tool.poetry.version` | `version = "0.4.0"`     |
| `ralph/__init__.py` | `__version__`         | `__version__ = "0.4.0"` |

The `commit-and-tag-version` tool updates all three files automatically during a release. If bumping manually, ensure
all three files are updated together.

### Makefile VERSION

The `Makefile` also contains a `VERSION` variable for display purposes. Update it when releasing:

```makefile
VERSION := 0.4.0
```

## Current Version: 0.x

The project is currently at version **0.x**, which has special meaning under SemVer:

> Major version zero (0.y.z) is for initial development. Anything MAY change at any time. The public API SHOULD NOT be
> considered stable.

This means:

- **MINOR bumps (0.x.0)** may contain breaking changes.
- **PATCH bumps (0.x.y)** should still be backwards-compatible bug fixes.
- The port interfaces (`BackendPort`, `ConfigPort`, `StatePort`) may change between minor versions.
- The CLI commands and flags may change between minor versions.

Once the project reaches **1.0.0**, the full SemVer contract applies and breaking changes require a MAJOR bump.

## Pre-release Versions

Pre-release versions use a hyphen-separated identifier after the patch number:

```text
0.4.0-alpha.1    # First alpha -- unstable, incomplete features
0.4.0-alpha.2    # Second alpha
0.4.0-beta.1     # First beta -- feature-complete, may have bugs
0.4.0-beta.2     # Second beta
0.4.0-rc.1       # Release candidate -- production-ready unless bugs found
0.4.0-rc.2       # Second release candidate
0.4.0            # Stable release
```

### Pre-release Rules

1. Pre-release versions have **lower precedence** than the associated release: `0.4.0-alpha.1 < 0.4.0`.
2. Pre-release identifiers are compared left to right: `alpha < beta < rc`.
3. Numeric identifiers are compared as integers: `alpha.2 > alpha.1`.
4. Pre-release versions are **not installed by default** by package managers unless explicitly requested.

### Creating Pre-releases

```bash
# Alpha release
make release/minor -- --prerelease alpha

# Beta release
make release/minor -- --prerelease beta

# Release candidate
make release/minor -- --prerelease rc

# Graduate to stable
make release/minor
```

## Mapping Commits to Version Bumps

The version bump type is determined by commit messages since the last tag:

| Commit Type                                                 | Contains `BREAKING CHANGE`? | Version Bump            |
|-------------------------------------------------------------|-----------------------------|-------------------------|
| `feat`                                                      | No                          | MINOR                   |
| `feat`                                                      | Yes                         | MAJOR (or MINOR at 0.x) |
| `fix`                                                       | No                          | PATCH                   |
| `fix`                                                       | Yes                         | MAJOR (or MINOR at 0.x) |
| `perf`                                                      | No                          | PATCH                   |
| `docs`, `style`, `refactor`, `test`, `build`, `ci`, `chore` | No                          | No bump (unless forced) |
| Any                                                         | Yes                         | MAJOR (or MINOR at 0.x) |

The highest applicable bump wins. If there is at least one `feat`, the bump is MINOR even if there are also `fix`
commits.

## Version in Code

The version is available at runtime through the package:

```python
from ralph import __version__

print(__version__)  # "0.3.0"
```

The CLI exposes it via:

```bash
ralph version
# Ralph Orchestrator v0.3.0
```
