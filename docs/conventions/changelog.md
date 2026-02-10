# CHANGELOG Convention

This project maintains a `CHANGELOG.md` file following the [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
format. Entries are generated automatically from Conventional Commits and can also be added manually.

## Format

The CHANGELOG uses this structure:

```markdown
# Changelog

All notable changes to this project will be documented in this file.

## [0.4.0](https://github.com/user/ralph-orchestrator/compare/v0.3.0...v0.4.0) (2026-02-15)

### Features

* **orchestrator:** add retry logic with exponential
  backoff ([abc1234](https://github.com/user/ralph-orchestrator/commit/abc1234))

### Bug Fixes

* **state:** prevent phase_index overflow on
  resume ([def5678](https://github.com/user/ralph-orchestrator/commit/def5678))

### BREAKING CHANGES

* **config:** require backend.model field in ralph.yaml
```

### Section Ordering

Sections appear in this order within each version:

1. **BREAKING CHANGES** -- Always first when present
2. **Features** -- From `feat` commits
3. **Bug Fixes** -- From `fix` commits
4. **Performance Improvements** -- From `perf` commits
5. **Documentation** -- From `docs` commits (optional, often excluded)
6. **Other Changes** -- Refactors, chores, etc. (optional)

## Automated Generation

### commit-and-tag-version

The tool [commit-and-tag-version](https://github.com/absolute-version/commit-and-tag-version) (successor to
`standard-version`) generates CHANGELOG entries automatically:

```bash
# Generate entries from commits since the last tag
npx commit-and-tag-version
```

This tool:

1. Reads all commits since the last git tag.
2. Parses Conventional Commit messages.
3. Groups them by type.
4. Prepends a new version section to `CHANGELOG.md`.
5. Bumps the version (in configured files).
6. Creates a git commit and tag.

### Configuration

The tool is configured in `package.json` or `.versionrc.json`:

```json
{
    "types": [
        {
            "type": "feat",
            "section": "Features"
        },
        {
            "type": "fix",
            "section": "Bug Fixes"
        },
        {
            "type": "perf",
            "section": "Performance Improvements"
        },
        {
            "type": "docs",
            "section": "Documentation",
            "hidden": true
        },
        {
            "type": "style",
            "hidden": true
        },
        {
            "type": "refactor",
            "hidden": true
        },
        {
            "type": "test",
            "hidden": true
        },
        {
            "type": "build",
            "hidden": true
        },
        {
            "type": "ci",
            "hidden": true
        },
        {
            "type": "chore",
            "hidden": true
        }
    ],
    "bumpFiles": [
        {
            "filename": ".semver",
            "type": "plain-text"
        },
        {
            "filename": "pyproject.toml",
            "updater": "scripts/pyproject-updater.js"
        },
        {
            "filename": "ralph/__init__.py",
            "updater": "scripts/init-updater.js"
        }
    ]
}
```

### Handlebars Templates

Custom templates live in `.changelog-templates/` and control the output format:

```text
.changelog-templates/
  template.hbs        # Main template
  header.hbs          # Version header format
  commit.hbs          # Individual commit format
  footer.hbs          # Footer format
```

These templates allow customization of:

- How version headers are rendered (with or without compare links).
- How individual commit lines are formatted.
- Whether commit hashes link to the repository.

Reference the templates with:

```json
{
    "header": ".changelog-templates/header.hbs",
    "commitPartial": ".changelog-templates/commit.hbs",
    "mainTemplate": ".changelog-templates/template.hbs",
    "footerPartial": ".changelog-templates/footer.hbs"
}
```

## Manually Adding Entries

Sometimes changes do not map cleanly to a commit (e.g., summarizing a large refactor). To add manual entries:

1. Open `CHANGELOG.md`.
2. Find the `## [Unreleased]` section (create it if absent).
3. Add entries under the appropriate heading:

```markdown
## [Unreleased]

### Features

* **cli:** add `ralph status` command to show current loop state

### Bug Fixes

* **backend:** fix timeout not being respected on macOS
```

1. When the next release runs, `commit-and-tag-version` merges the `[Unreleased]` section into the new version heading.

## Rules

1. **Never edit past versions.** Only add entries to `[Unreleased]` or the current in-progress version.
2. **Use the same format** as the automated tool: `* **scope:** description ([hash](url))`.
3. **Write for users, not developers.** Describe the impact, not the implementation.
4. **One entry per logical change.** Do not duplicate information across sections.
5. **Keep descriptions concise.** One line per entry; use the commit body for details.
