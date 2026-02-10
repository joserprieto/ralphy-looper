# Release Workflow

This document describes the step-by-step process for releasing a new version of ralphy-looper. Releases are
automated through the Makefile and `commit-and-tag-version`.

## Prerequisites

Before starting a release, verify the following:

1. **Node.js 18+** -- Required for `npx commit-and-tag-version`. Run `npm install` to install dependencies.
2. **Clean working tree** -- No uncommitted changes (`git status` is clean).
3. **All tests passing** -- Run `make qa` to confirm lint, typecheck, and tests pass.
4. **On the correct branch** -- Releases are cut from `main`.
5. **Up to date with remote** -- Run `git pull --rebase` to sync with origin.

```bash
# Verify prerequisites
git status                  # Must be clean
make qa                     # Must pass: lint + typecheck + tests
git pull --rebase origin main
```

## Release Commands

The Makefile provides targets for each bump type:

| Command              | Version Bump           | Example          |
|----------------------|------------------------|------------------|
| `make release/patch` | PATCH (0.3.0 -> 0.3.1) | Bug fixes only   |
| `make release/minor` | MINOR (0.3.0 -> 0.4.0) | New features     |
| `make release/major` | MAJOR (0.3.0 -> 1.0.0) | Breaking changes |

## Step-by-Step Process

### 1. Dry Run First

Always perform a dry run to preview what will happen:

```bash
make release/dry-run
```

The dry run:

- Shows the current version and the computed next version.
- Lists the commits that will be included.
- Previews the CHANGELOG entries that will be generated.
- Does **not** modify any files, create commits, or create tags.

Review the output carefully before proceeding.

### 2. Execute the Release

Once satisfied with the dry run, execute the release:

```bash
# For a patch release (bug fixes)
make release/patch

# For a minor release (new features)
make release/minor

# For a major release (breaking changes)
make release/major
```

### 3. What Happens During a Release

The release command performs these steps in two phases:

**Phase 1 -- `npx commit-and-tag-version --skip.commit --skip.tag`:**

1. **Version bump** -- Updates the version in:
    - `.semver`
    - `pyproject.toml` (`tool.poetry.version`)
    - `ralph/__init__.py` (`__version__`)
    - `Makefile` (`VERSION`)
2. **CHANGELOG update** -- Prepends a new version section to `CHANGELOG.md` with entries parsed from Conventional
   Commits since the last tag.

**Phase 2 -- `poetry run git commit` + `git tag` (Makefile):**

1. **Git commit** -- Stages the bumped files and creates a commit with message `chore(release): <version>`.
   Uses `poetry run git commit` so that pre-commit hooks (which live in `.venv/bin/`) resolve correctly.
2. **Git tag** -- Creates an annotated tag `v<version>` (e.g., `v0.4.0`).

> **Why two phases?** `commit-and-tag-version` (Node.js) runs `git commit` via `child_process`, which does not
> have `.venv/bin` in `PATH`. This causes pre-commit hooks to fail with `pre-commit: not found`. By skipping
> the commit/tag in npx and handling them in Make via `poetry run`, hooks execute correctly.

### 4. Post-Release

After the release command completes, push the commit and tag to the remote:

```bash
# Push the commit and tag together
git push --follow-tags origin main
```

Then create a GitHub release:

```bash
# Create a GitHub release from the tag
gh release create v0.4.0 --generate-notes

# Or with a custom title and the CHANGELOG section as body
gh release create v0.4.0 \
  --title "v0.4.0" \
  --notes "See CHANGELOG.md for details"
```

## Complete Release Checklist

```text
[ ] Working tree is clean
[ ] On main branch
[ ] Pulled latest from remote
[ ] make qa passes (lint + typecheck + tests)
[ ] make release/dry-run reviewed
[ ] make release/<patch|minor|major> executed
[ ] Verified: .semver, pyproject.toml, ralph/__init__.py updated
[ ] Verified: CHANGELOG.md has new section
[ ] Verified: git tag exists (git tag -l)
[ ] git push --follow-tags origin main
[ ] GitHub release created (gh release create)
```

## Pre-release Workflow

For pre-releases (alpha, beta, release candidate):

```bash
# Dry run
make release/dry-run

# Alpha
make release/minor -- --prerelease alpha
# Creates: 0.4.0-alpha.0

# Subsequent alpha
make release/minor -- --prerelease alpha
# Creates: 0.4.0-alpha.1

# Beta
make release/minor -- --prerelease beta
# Creates: 0.4.0-beta.0

# Release candidate
make release/minor -- --prerelease rc
# Creates: 0.4.0-rc.0

# Graduate to stable
make release/minor
# Creates: 0.4.0
```

## Hotfix Workflow

For urgent patches to a released version:

1. Ensure you are on `main` and the working tree is clean.
2. Apply the fix and commit using Conventional Commits (`fix(scope): ...`).
3. Run `make release/patch`.
4. Push with `git push --follow-tags origin main`.

```bash
# Apply fix
git add ralph/app/orchestrator.py
git commit -m "fix(orchestrator): handle empty output without crashing"

# Release
make release/dry-run
make release/patch
git push --follow-tags origin main
gh release create v0.3.1 --generate-notes
```

## Troubleshooting

### Release failed midway

If the release command fails after bumping files but before committing:

```bash
# Check what was modified
git status
git diff

# Reset to the state before the release
git checkout -- .semver pyproject.toml ralph/__init__.py Makefile CHANGELOG.md

# Fix the issue and retry
make release/<type>
```

### Pre-commit hook fails during release

This should not happen with the current Makefile setup (which uses `poetry run git commit`).
If it does, verify that `poetry run pre-commit --version` works. If the virtualenv is corrupted,
run `make install` and retry.

### Wrong version bumped

If you created a release with the wrong bump type:

```bash
# Delete the local tag
git tag -d v0.4.0

# Reset the commit
git reset --soft HEAD~1

# Restore files and redo
git checkout -- .semver pyproject.toml ralph/__init__.py CHANGELOG.md
make release/<correct-type>
```

**Warning:** If the tag was already pushed to the remote, coordinate with the team before deleting remote tags.

### Tag already exists

```bash
# Delete local tag and retry
git tag -d v0.4.0
make release/<type>
```
