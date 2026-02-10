# Conventions Hub

This directory contains all project conventions for **ralphy-looper**. Every contributor and automated tool should
follow these standards to keep the project consistent.

## Convention Documents

| Document                             | Description                        | When to Consult                                     |
|--------------------------------------|------------------------------------|-----------------------------------------------------|
| [commits.md](commits.md)             | Conventional Commits specification | Before every `git commit`                           |
| [changelog.md](changelog.md)         | CHANGELOG format and automation    | When preparing a release or adding manual entries   |
| [versioning.md](versioning.md)       | Semantic Versioning strategy       | When bumping versions or interpreting compatibility |
| [releases.md](releases.md)           | Release workflow                   | When cutting a new release                          |
| [makefile.md](makefile.md)           | Makefile as task orchestrator      | When running or adding project commands             |
| [hooks.md](hooks.md)                 | Git hooks (pre-commit, pre-push)   | After cloning or when hooks misbehave               |
| [documentation.md](documentation.md) | Documentation conventions          | When writing or organizing documentation            |
| [testing.md](testing.md)             | Testing strategy and conventions   | When writing or running tests                       |
| [poetry.md](poetry.md)               | Dependency management with Poetry   | When adding dependencies or setting up dev environment |
| [mise.md](mise.md)                   | Python version management with mise | After cloning or when setting up dev environment   |

## Quick Reference

```text
Commit format:    <type>(<scope>): <description>
Version file:     .semver (single source of truth)
Bump targets:     .semver, pyproject.toml, ralph/__init__.py
Run commands:     make <target>
Release flow:     make release/dry-run -> make release/minor -> git push --follow-tags
Docs format:      Markdown, kebab-case filenames, ATX headings
```

### Commit Types at a Glance

| Type       | Purpose                                | Bumps |
|------------|----------------------------------------|-------|
| `feat`     | New feature                            | MINOR |
| `fix`      | Bug fix                                | PATCH |
| `docs`     | Documentation only                     | --    |
| `style`    | Formatting, whitespace                 | --    |
| `refactor` | Code restructuring, no behavior change | --    |
| `perf`     | Performance improvement                | PATCH |
| `test`     | Adding or updating tests               | --    |
| `build`    | Build system or dependencies           | --    |
| `ci`       | CI/CD configuration                    | --    |
| `chore`    | Maintenance tasks                      | --    |

### Scopes for ralphy-looper

| Scope          | Layer / Component                                                         |
|----------------|---------------------------------------------------------------------------|
| `orchestrator` | Core loop logic (`ralph/app/orchestrator.py`)                             |
| `backend`      | Backend adapters (`ralph/adapters/backends/`)                             |
| `cli`          | CLI adapter (`ralph/adapters/cli/`)                                       |
| `config`       | Configuration loading (`ralph/adapters/config/`, `ralph/ports/config.py`) |
| `state`        | State management (`ralph/app/state.py`, `ralph/ports/state.py`)           |
| `ports`        | Port interfaces (`ralph/ports/`)                                          |
| `deps`         | Dependency management (`pyproject.toml`, `poetry.lock`)                   |

## How to Use This Hub

1. **New contributor?** Read all documents in order, starting with [commits.md](commits.md).
2. **Writing a commit?** Check [commits.md](commits.md) for the format and valid scopes.
3. **Preparing a release?** Follow [releases.md](releases.md) step by step.
4. **Adding a Makefile target?** See the conventions in [makefile.md](makefile.md).
5. **Writing docs?** Follow the style guide in [documentation.md](documentation.md).
