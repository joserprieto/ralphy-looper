# Git Hooks

Ralph Orchestrator uses [pre-commit](https://pre-commit.com/) to manage Git hooks that enforce code quality
automatically on every commit and push.

## Installation

```bash
# Install both pre-commit and pre-push hooks (recommended)
make hooks/install

# Or manually:
poetry run pre-commit install
poetry run pre-commit install --hook-type pre-push
```

> **Important**: Run `make hooks/install` after cloning the repository. Without this step, hooks will not run and
> quality checks must be done manually.

## Hook Stages

### pre-commit (runs on `git commit`)

These hooks run automatically before every commit. If any hook fails, the commit is aborted until the issues are fixed.

| Hook                   | Source                                                             | Description                                                  |
|------------------------|--------------------------------------------------------------------|--------------------------------------------------------------|
| `trailing-whitespace`  | [pre-commit-hooks](https://github.com/pre-commit/pre-commit-hooks) | Trims trailing whitespace                                    |
| `end-of-file-fixer`    | pre-commit-hooks                                                   | Ensures files end with a newline (excludes `.semver`, see [below](#semver-exclusion)) |
| `check-yaml`           | pre-commit-hooks                                                   | Validates YAML syntax                                        |
| `check-toml`           | pre-commit-hooks                                                   | Validates TOML syntax                                        |
| `check-merge-conflict` | pre-commit-hooks                                                   | Detects unresolved merge conflict markers                    |
| `ruff`                 | [ruff-pre-commit](https://github.com/astral-sh/ruff-pre-commit)    | Lints Python code (with `--fix` for auto-fixable issues)     |
| `ruff-format`          | ruff-pre-commit                                                    | Checks Python code formatting (fails if reformatting needed) |

### pre-push (runs on `git push`)

This hook runs the full QA pipeline before pushing to the remote. If it fails, the push is aborted.

| Hook          | Source | Description                                            |
|---------------|--------|--------------------------------------------------------|
| `pre-push-qa` | local  | Runs `make qa/pre-push` (lint + typecheck + all tests) |

## Configuration

All hooks are configured in `.pre-commit-config.yaml` at the project root:

```yaml
repos:
    -   repo: https://github.com/pre-commit/pre-commit-hooks
        rev: v5.0.0
        hooks:
            -   id: trailing-whitespace
            -   id: end-of-file-fixer
                exclude: '^\.semver$'
            -   id: check-yaml
            -   id: check-toml
            -   id: check-merge-conflict

    -   repo: https://github.com/astral-sh/ruff-pre-commit
        rev: v0.1.14
        hooks:
            -   id: ruff
                args: [ --fix ]
            -   id: ruff-format
                args: [ --check ]

    -   repo: local
        hooks:
            -   id: pre-push-qa
                name: pre-push quality checks
                entry: make qa/pre-push
                language: system
                always_run: true
                pass_filenames: false
                stages: [ pre-push ]
```

## Exclusions

### `.semver` and `end-of-file-fixer` {#semver-exclusion}

The `.semver` file is excluded from the `end-of-file-fixer` hook:

```yaml
- id: end-of-file-fixer
  exclude: '^\.semver$'
```

**Why?** The `.semver` file is a plain-text version file managed by
[commit-and-tag-version](https://github.com/absolute-version/commit-and-tag-version).
Its built-in `plain-text` writer writes the version string **without** a trailing newline,
which is the [convention in the Node/semver ecosystem](https://github.com/concourse/semver-resource/issues/30) —
semver parsers may fail when encountering trailing whitespace (`\n`, `\r`, etc.).

Without this exclusion, the release workflow breaks:

1. `commit-and-tag-version` writes `0.4.0` (no `\n`) and stages the file
2. `end-of-file-fixer` adds `\n` → file changes after staging
3. The release commit fails because the staged content no longer matches the working tree

## Common Commands

```bash
# Run all pre-commit hooks manually on all files
poetry run pre-commit run --all-files

# Run a specific hook
poetry run pre-commit run ruff --all-files
poetry run pre-commit run ruff-format --all-files

# Update hook versions to latest
poetry run pre-commit autoupdate

# Skip hooks temporarily (use with caution)
git commit --no-verify -m "wip: temporary commit"
git push --no-verify
```

## Workflow

### Normal Development

```
1. Edit code
2. git add <files>
3. git commit -m "feat(scope): description"
   ↳ pre-commit hooks run automatically
   ↳ If ruff finds auto-fixable issues → fixes them, commit aborts
   ↳ Re-stage fixed files: git add <files> && git commit
4. git push
   ↳ pre-push hook runs make qa/pre-push
   ↳ If lint/typecheck/tests fail → push aborted, fix and retry
```

### When a Hook Fails

**pre-commit (formatting/lint)**:

```bash
# ruff-format failed? Auto-format and re-commit:
poetry run ruff format ralph/ tests/
git add -u && git commit -m "style: format code"

# ruff lint failed? Check and fix:
poetry run ruff check ralph/ tests/ --fix
git add -u && git commit -m "fix: lint issues"
```

**pre-push (tests/typecheck)**:

```bash
# Run the full QA pipeline to see what failed:
make qa/pre-push

# Fix the issue, then:
git add <files> && git commit -m "fix: ..."
git push
```

## Troubleshooting

| Problem                        | Solution                                                |
|--------------------------------|---------------------------------------------------------|
| Hooks not running              | Run `make hooks/install`                                |
| `pre-commit` command not found | Run `poetry install` first                              |
| Hook environment stale         | Run `poetry run pre-commit clean && make hooks/install` |
| Need to push urgently          | `git push --no-verify` (document why in next commit)    |
