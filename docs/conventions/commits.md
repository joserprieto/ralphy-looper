# Conventional Commits

This project follows the [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) specification (v1.0.0).
Every commit message must conform to the format defined here.

## Format

```text
<type>(<scope>): <description>

[optional body]

[optional footer(s)]
```

### Rules

- **type** is mandatory and must be one of the types listed below.
- **scope** is optional but strongly recommended. Use one of the project-specific scopes.
- **description** starts with a lowercase letter and does not end with a period.
- **body** provides additional context. Separate it from the description with a blank line.
- **footer** uses `git trailer` format (e.g., `Reviewed-by: Name`).

## Types

| Type       | Purpose                                                       | SemVer Impact |
|------------|---------------------------------------------------------------|---------------|
| `feat`     | A new feature visible to the user                             | MINOR bump    |
| `fix`      | A bug fix                                                     | PATCH bump    |
| `docs`     | Documentation-only changes                                    | No bump       |
| `style`    | Formatting, whitespace, missing semicolons -- no logic change | No bump       |
| `refactor` | Code restructuring without changing external behavior         | No bump       |
| `perf`     | Performance improvement                                       | PATCH bump    |
| `test`     | Adding or correcting tests                                    | No bump       |
| `build`    | Changes to the build system or external dependencies          | No bump       |
| `ci`       | Changes to CI/CD configuration files and scripts              | No bump       |
| `chore`    | Other maintenance tasks (tooling, linting config, etc.)       | No bump       |

## Scopes

Use the following scopes specific to ralph-orchestrator:

| Scope          | Applies To                                                                          |
|----------------|-------------------------------------------------------------------------------------|
| `orchestrator` | Core orchestration loop (`ralph/app/orchestrator.py`)                               |
| `backend`      | Backend adapters -- Claude, Gemini, Codex (`ralph/adapters/backends/`)              |
| `cli`          | CLI adapter and commands (`ralph/adapters/cli/typer_app.py`)                        |
| `config`       | Configuration loading and types (`ralph/adapters/config/`, `ralph/ports/config.py`) |
| `state`        | State management (`ralph/app/state.py`, `ralph/ports/state.py`)                     |
| `ports`        | Port interfaces / contracts (`ralph/ports/`)                                        |
| `deps`         | Dependency management (`pyproject.toml`, `poetry.lock`)                             |

When a change spans multiple scopes, either pick the most significant one or omit the scope entirely.

## Breaking Changes

Breaking changes must be indicated in one of two ways:

### Option 1: Exclamation mark after type/scope

```text
feat(config)!: change configuration schema to v2
```

### Option 2: BREAKING CHANGE footer

```text
refactor(ports): redesign BackendPort protocol

BREAKING CHANGE: BackendPort.execute now returns a BackendResult dataclass
instead of a tuple. All backend adapters must be updated.
```

Both approaches trigger a MAJOR version bump (once the project reaches 1.0.0). While the project is at 0.x, breaking
changes bump MINOR.

## Examples

### feat -- New feature

```text
feat(orchestrator): add retry logic with exponential backoff

Iterations that fail with a transient error are retried up to 3 times
with exponential backoff before counting as a consecutive error.
```

### fix -- Bug fix

```text
fix(state): prevent phase_index overflow when resuming completed runs
```

### docs -- Documentation

```text
docs: add conventional commits convention document
```

### style -- Formatting

```text
style(backend): apply ruff formatting to adapter modules
```

### refactor -- Restructure without behavior change

```text
refactor(orchestrator): extract signal detection into dedicated method
```

### perf -- Performance improvement

```text
perf(config): cache parsed YAML to avoid repeated file reads
```

### test -- Tests

```text
test(orchestrator): add integration test for multi-phase execution
```

### build -- Build system / dependencies

```text
build(deps): upgrade typer from 0.21.1 to 0.22.0
```

### ci -- CI/CD

```text
ci: add GitHub Actions workflow for running tests on push
```

### chore -- Maintenance

```text
chore: update ruff lint rules to include UP and SIM categories
```

### Breaking change

```text
feat(config)!: require backend.model field in ralph.yaml

BREAKING CHANGE: The backend section of ralph.yaml now requires a `model`
field. Existing configurations without this field will fail validation.
```

## Commit Message Best Practices

1. **Keep the subject line under 72 characters.** The type, scope, and colon count toward this limit.
2. **Use the imperative mood** in the description: "add feature" not "added feature" or "adds feature".
3. **Explain why, not what** in the body. The diff shows what changed; the message should explain the motivation.
4. **Reference issues** in the footer when applicable: `Closes #42` or `Refs #17`.
5. **One logical change per commit.** Split unrelated changes into separate commits.

## Tooling

Commit messages are validated by [commitlint](https://commitlint.js.org/) (when configured) or can be checked manually
against this document. The `commit-and-tag-version` tool parses these messages to generate CHANGELOG entries
automatically.
