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
    ci/                   # CI helper scripts (build, test, deploy)
    issues/
      lib/                # Shared library modules for issue automation
  workflows/              # GitHub Actions workflow definitions
  GITHUB.md              # This file
  PULL_REQUEST_TEMPLATE.md  # Default PR template
```

## Labels

Labels are defined in `.github/config/labels.json` and can be synchronized to the
repository using the GitHub CLI or a label-sync action.

### Label Categories

| Category | Labels | Purpose |
|----------|--------|---------|
| CI Automation | `ci-failure`, `automated` | Applied automatically by CI workflows to track failures |
| Job Tracking | `job:lint`, `job:typecheck`, `job:test` | Identify which CI job produced a failure |
| Issue Triage | `bug`, `enhancement`, `documentation` | Standard issue classification |
| Community | `good first issue`, `question` | Community engagement and onboarding |

### Syncing Labels

To apply label definitions to the repository:

```bash
# Using GitHub CLI with the labels.json file
gh label list
# Or use a label-sync GitHub Action in a workflow
```

## Workflows

Workflow files live in `.github/workflows/`. They define the CI/CD pipeline for the
project.

### Expected Workflow Pipeline

| Workflow | Trigger | Jobs |
|----------|---------|------|
| CI | Push to `main`, PRs | lint, typecheck, test |
| Release | Tag push (`v*`) | build, publish |

### CI Jobs

Each CI job corresponds to a Makefile target:

- **lint** -- Runs `make lint` (ruff check)
- **typecheck** -- Runs `make typecheck` (mypy strict)
- **test** -- Runs `make test` (pytest)

When a CI job fails, an automated issue may be created with the `ci-failure`, `automated`,
and the corresponding `job:*` label.

## Scripts

### CI Scripts (`scripts/ci/`)

Helper scripts invoked by GitHub Actions workflows. These encapsulate multi-step CI
operations that are too complex for inline workflow YAML.

### Issue Scripts (`scripts/issues/`)

Scripts for automated issue management (e.g., creating issues on CI failure, deduplicating
issues, closing stale issues).

Shared utilities live in `scripts/issues/lib/`.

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

The repository uses `pre-commit` (configured in `.pre-commit-config.yaml` at the repo
root) to enforce code quality on every commit:

- **Trailing whitespace** removal
- **End-of-file fixer** (ensures newline at EOF)
- **YAML and TOML validation**
- **Merge conflict marker** detection
- **Ruff** linting with auto-fix and format checking

A **pre-push** hook runs `make qa/pre-push` to execute the full quality pipeline before
pushing to the remote.

## Automation Flow

1. Developer commits code -- pre-commit hooks run ruff and basic checks.
2. Developer pushes -- pre-push hook runs full QA (`make qa/pre-push`).
3. GitHub receives push -- CI workflow triggers lint, typecheck, and test jobs.
4. If a CI job fails -- an issue is automatically created with appropriate labels.
5. PR is opened -- the PR template guides the author through the checklist.
6. On merge to `main` -- release workflows may trigger based on tags.
