# GitHub Configuration - Ralph Orchestrator

This document describes the GitHub-specific configuration, workflows, scripts, labels,
and templates used in this repository.

## Directory Structure

```
.github/
  config/
    labels.json           # Label definitions for issues and PRs
  ISSUE_TEMPLATE/
    bug_report.md         # Bug report issue template
    feature_request.md    # Feature request issue template
  scripts/
    ci/                   # CI helper scripts (on-failure, on-success)
    issues/
      lib/                # Shared library modules for issue automation
  workflows/
    ci.yml                # Main CI pipeline
    labels.yml            # Automatic label sync from labels.json
  GITHUB.md              # This file
  PULL_REQUEST_TEMPLATE.md  # Default PR template
```

## Labels

Labels are defined in `.github/config/labels.json` and are automatically synchronized
to the repository via the `labels.yml` workflow (using `EndBug/label-sync`).

### Label Categories

| Category | Labels | Purpose |
|----------|--------|---------|
| CI Automation | `ci-failure`, `automated` | Applied automatically by CI workflows to track failures |
| Job Tracking | `job:lint`, `job:typecheck`, `job:test` | Identify which CI job produced a failure |
| Issue Triage | `bug`, `enhancement`, `documentation` | Standard issue classification |
| Community | `good first issue`, `question` | Community engagement and onboarding |

### Syncing Labels

Labels sync automatically when `.github/config/labels.json` is pushed to `main`.
Manual sync can also be triggered via the Actions tab (workflow dispatch).

## Workflows

Workflow files live in `.github/workflows/`.

### CI Pipeline (`ci.yml`)

| Job | Trigger | What it does |
|-----|---------|--------------|
| **lint** | Push to `main`, PRs | `ruff check`, `ruff format --check`, markdownlint |
| **shell-lint** | Push to `main`, PRs | `shellcheck` on `.github/scripts/` and `tests/e2e/mock_backends/` |
| **typecheck** | Push to `main`, PRs | `mypy ralph/` (strict mode) |
| **test** | Push to `main`, PRs | `pytest` with matrix (py3.11, 3.12, 3.13) and coverage |
| **ci-summary** | Always (after all jobs) | Aggregates results, creates/closes issues on `main` |

On `main` branch failures, the `ci-summary` job invokes `scripts/ci/on-failure.sh`
to create a GitHub issue with appropriate labels. On success, `scripts/ci/on-success.sh`
closes any open failure issues.

### Label Sync (`labels.yml`)

Syncs labels from `.github/config/labels.json` on push to `main` (when labels.json changes)
or manual dispatch. Uses `EndBug/label-sync@v2` with `delete-other-labels: false`.

## Scripts

### CI Scripts (`scripts/ci/`)

- **on-failure.sh** -- Creates a GitHub issue when a CI job fails on `main`.
  Includes job name, run URL, commit info, and CI labels. Deduplicates via search.
- **on-success.sh** -- Closes open CI failure issues when the job passes on `main`.
  Adds a resolution comment with commit and actor info.

### Issue Scripts (`scripts/issues/`)

- **create.sh** -- Creates a GitHub issue with title, body, and labels.
- **search.sh** -- Searches for open issues by label combination.
- **close.sh** -- Closes an issue with a comment.
- **lib/common.sh** -- Shared logging helpers, label constants, and auth validation.

## Issue Templates

Two issue templates are provided:

- **Bug Report** (`ISSUE_TEMPLATE/bug_report.md`) -- Structured template for reporting
  bugs with reproduction steps, expected behavior, and environment details.
- **Feature Request** (`ISSUE_TEMPLATE/feature_request.md`) -- Structured template for
  proposing new features or enhancements.

## Pull Request Template

The default PR template (`PULL_REQUEST_TEMPLATE.md`) includes:

- A summary section for describing the change
- Type-of-change checkboxes (bug fix, feature, refactor, docs, etc.)
- A checklist ensuring quality gates are met before merge (tests, mypy, conventional
  commits, ADR, docs)

## Pre-commit Hooks

The repository uses `pre-commit` (configured in `.pre-commit-config.yaml`) with a
3-layer quality gate model:

### Pre-commit Stage (fast, auto-fix)

- **Trailing whitespace** removal
- **End-of-file fixer** (ensures newline at EOF)
- **YAML and TOML validation**
- **Merge conflict marker** detection
- **Ruff** linting with auto-fix and format checking
- **shellcheck** -- Static analysis of shell scripts
- **shfmt** -- Shell script formatting (2-space indent)
- **markdownlint** -- Markdown linting with auto-fix
- **deptry** -- Unused/missing dependency detection

### Commit-msg Stage

- **gitlint** -- Validates commit messages follow Conventional Commits format
  (types: feat, fix, docs, style, refactor, test, chore, ci, perf, build, revert)

### Pre-push Stage

- **pre-push-qa** -- Runs `make qa/pre-push` (full quality pipeline: lint, typecheck, tests)

### Installing Hooks

```bash
make hooks/install
# Installs pre-commit, commit-msg, and pre-push hooks
```

## Automation Flow

1. Developer commits code -- pre-commit hooks run ruff, shellcheck, markdownlint, and
   basic checks. The commit-msg hook validates Conventional Commits format via gitlint.
2. Developer pushes -- pre-push hook runs full QA (`make qa/pre-push`).
3. GitHub receives push -- CI workflow triggers lint, shell-lint, typecheck, and test jobs.
4. If a CI job fails on `main` -- an issue is automatically created with appropriate labels.
5. If a CI job succeeds on `main` -- any open failure issue for that job is auto-closed.
6. PR is opened -- the PR template guides the author through the checklist.
7. On merge to `main` -- release workflows may trigger based on tags.
