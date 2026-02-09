# Documentation Conventions

This document defines the standards for writing and organizing documentation in ralph-orchestrator.

## Markdown Style Guide

### Headings

- Use **ATX-style headings** (`#`, `##`, `###`). Do not use Setext-style (underlines).
- Use **Title Case** for top-level headings (`# Release Workflow`).
- Use **Sentence case** for sub-headings (`## Step-by-step process`), except for proper nouns.
- Leave one blank line before and after every heading.
- Do not skip heading levels (e.g., do not jump from `##` to `####`).

```markdown
# Document Title

## First Section

### Subsection
```

### Lists

- Use `-` (hyphen) for unordered lists, not `*` or `+`.
- Use `1.` for ordered lists (let Markdown auto-number).
- Indent nested lists with 2 spaces.
- Leave a blank line before the first list item if the list follows a paragraph.

```markdown
Prerequisites:

- Python 3.11+
- Poetry installed
    - Version 1.7 or later
    - Configured with virtualenvs.in-project = true
```

### Code Blocks

- Always specify the language for fenced code blocks.
- Use backtick fences (`` ``` ``), not tilde fences (`~~~`).
- Use `text` as the language for plain output or pseudo-code.
- Use inline code (`` `backticks` ``) for file names, commands, variables, and config values within prose.

````markdown
```python
from ralph import Orchestrator
```

```bash
make install
```

```text
0.3.0
```
````

### Links

- Use inline links: `[text](url)`.
- Use relative paths for internal links: `[commits](commits.md)`.
- For long URLs, use reference-style links at the bottom of the file.

### Tables

- Use Markdown tables for structured data.
- Align the pipe characters for readability.
- Keep cells concise; move details to prose below the table.

```markdown
| Target | Description |
|--------|-------------|
| `make test` | Run all tests |
| `make lint` | Run linter |
```

### Emphasis

- Use `**bold**` for UI elements, important terms on first use, and warnings.
- Use `*italic*` sparingly, for titles of works or introducing terms.
- Use `` `code` `` for anything that appears in source code or the terminal.

### Line Length

- No hard line-length limit for Markdown prose (let editors wrap).
- Keep table rows and code blocks under 100 characters when practical.

## File Naming Conventions

- Use **kebab-case** for all documentation files: `multi-account.md`, `release-workflow.md`.
- Use lowercase only.
- Use `.md` extension for all Markdown files.
- Name files after their content, not their location: `commits.md` not `conventions-commits.md`.

## ADR Format

Architecture Decision Records follow [MADR](https://adr.github.io/madr/) format.

### Numbering

- ADRs are numbered sequentially with 4-digit zero-padded numbers: `0001`, `0002`.
- File name format: `docs/adr/NNNN-short-title.md`.
- Never renumber existing ADRs.

### Template

```markdown
# NNNN - Decision Title

## Status

Accepted | Superseded by [NNNN](NNNN-title.md) | Deprecated

## Context

What is the issue that we are seeing that is motivating this decision?

## Decision

What is the change that we are proposing and/or doing?

## Consequences

What becomes easier or more difficult to do because of this change?
```

### ADR Statuses

| Status     | Meaning                                        |
|------------|------------------------------------------------|
| Proposed   | Under discussion, not yet decided              |
| Accepted   | Decision has been made and is in effect        |
| Deprecated | No longer applies, kept for historical context |
| Superseded | Replaced by a newer ADR (link to it)           |

## Where to Put Documentation

### docs/ Directory Structure

```text
docs/
  conventions/          # Project conventions (this directory)
    index.md            # Hub linking to all convention documents
    commits.md          # Conventional Commits
    changelog.md        # CHANGELOG format
    versioning.md       # Semantic Versioning
    releases.md         # Release workflow
    makefile.md         # Makefile usage
    documentation.md    # Documentation conventions (this file)
  adr/                  # Architecture Decision Records
    0001-hexagonal-architecture.md
    0002-strategy-pattern-backends.md
  claude-usage-api.md   # Feature-specific documentation
  multi-account.md      # Feature-specific documentation
  subagent-support.md   # Feature-specific documentation
```

### Document Placement Rules

| Type of Document        | Location            | Example                                   |
|-------------------------|---------------------|-------------------------------------------|
| Project conventions     | `docs/conventions/` | `docs/conventions/commits.md`             |
| Architecture decisions  | `docs/adr/`         | `docs/adr/0001-hexagonal-architecture.md` |
| Feature documentation   | `docs/`             | `docs/multi-account.md`                   |
| API reference           | `docs/api/`         | `docs/api/backend-port.md`                |
| User-facing guides      | `docs/guides/`      | `docs/guides/getting-started.md`          |
| Project overview        | Repository root     | `README.md`                               |
| Contribution guidelines | Repository root     | `CONTRIBUTING.md`                         |
| Change history          | Repository root     | `CHANGELOG.md`                            |
| Planned work            | Repository root     | `ROADMAP.md`                              |
| Inline documentation    | Source files        | Docstrings in Python modules              |

### Source Code Documentation

Python docstrings follow Google style:

```python
def execute(self, prompt_file: Path, timeout: int) -> tuple[str, int]:
    """Execute the backend and return output.

    Args:
        prompt_file: Path to the prompt file.
        timeout: Maximum execution time in seconds.

    Returns:
        Tuple of (combined stdout+stderr output, exit code).

    Raises:
        FileNotFoundError: If prompt_file does not exist.
    """
```

Docstring rules:

- Every public module, class, and function must have a docstring.
- Use triple double-quotes (`"""`).
- First line is a one-line summary ending with a period.
- Separate the summary from the body with a blank line.
- Document Args, Returns, Raises, and Yields sections as applicable.

## Writing Guidelines

1. **Write for the reader.** Assume they are a new contributor who knows Python but not this project.
2. **Be concise.** Remove filler words. Prefer short sentences.
3. **Use active voice.** "Run `make test`" not "Tests can be run by executing...".
4. **Show, then tell.** Lead with a code example, then explain it.
5. **Keep documents focused.** One topic per document. Link to related documents instead of duplicating content.
6. **Update docs with code.** When a PR changes behavior, update the corresponding documentation in the same PR.
