# Security Policy

## Supported Versions

| Version | Supported          |
|---------|--------------------|
| 0.3.x   | Yes                |
| < 0.3   | No                 |

## Reporting

If you discover a security issue, please report it by opening a GitHub issue
with the label `security`. For sensitive issues, contact the maintainers directly.

## Scope

Ralph Orchestrator executes external CLI commands (Claude, Gemini, Codex) as
subprocesses. Users are responsible for ensuring the backend commands they
configure are trusted and their prompt files do not contain injection vectors.

## Best Practices

- Pin backend versions in your configuration
- Review prompt files before execution
- Use `--dry-run` to validate before running
- Keep dependencies updated via `poetry update`
