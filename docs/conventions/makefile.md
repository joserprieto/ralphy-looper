# Makefile as Task Orchestrator

The `Makefile` at the repository root is the single entry point for all project tasks. Every developer command should be
run through `make <target>` to ensure consistency across environments.

## Running Commands

```bash
# Basic usage
make <target>

# Pass arguments to a target
make run ARGS="run ralph.yaml"

# See all available targets
make help
```

## Available Targets

### Dependency Checks

| Target            | Description                                                      |
|-------------------|------------------------------------------------------------------|
| `make check/deps` | Check that Makefile dependencies are installed (python3, poetry) |
| `make check/venv` | Check that the virtual environment exists                        |

### Installation

| Target         | Description                             |
|----------------|-----------------------------------------|
| `make install` | Install project dependencies via Poetry |

### Running

| Target             | Description                                      |
|--------------------|--------------------------------------------------|
| `make run`         | Run ralph CLI (use `ARGS="..."` for arguments)   |
| `make run/init`    | Initialize a new project (`ARGS="project-name"`) |
| `make run/version` | Show ralph version                               |

### Testing

| Target                  | Description                                       |
|-------------------------|---------------------------------------------------|
| `make test`             | Run all tests                                     |
| `make test/unit`        | Run unit tests only (`tests/unit/`)               |
| `make test/integration` | Run integration tests only (`tests/integration/`) |
| `make test/cov`         | Run tests with coverage report                    |

### Code Quality

| Target           | Description                                      |
|------------------|--------------------------------------------------|
| `make lint`      | Run linter (ruff check)                          |
| `make lint/fix`  | Fix lint issues automatically (ruff check --fix) |
| `make format`    | Format code (ruff format)                        |
| `make typecheck` | Run type checker (mypy)                          |
| `make qa`        | Run all quality checks: lint + typecheck + test  |

### Cleanup

| Target           | Description                                                   |
|------------------|---------------------------------------------------------------|
| `make clean`     | Remove temporary files (`__pycache__`, `.pytest_cache`, etc.) |
| `make clean/all` | Remove everything including the virtual environment           |

## Common Workflows

### First-time Setup

```bash
make check/deps     # Verify python3 and poetry are available
make install        # Install dependencies and create virtualenv
make qa             # Verify everything works
```

### Daily Development

```bash
make test/unit      # Run unit tests during development
make lint/fix       # Auto-fix lint issues
make format         # Format code
make qa             # Full quality check before committing
```

### Before a Pull Request

```bash
make qa             # Lint + typecheck + all tests
make test/cov       # Check coverage report
```

### Releasing

```bash
make qa                 # Ensure quality gates pass
make release/dry-run    # Preview the release
make release/minor      # Execute the release
```

## Conventions for Adding New Targets

When adding new targets to the Makefile, follow these conventions:

### 1. Naming

- Use **lowercase** with **forward slashes** as namespace separators: `test/unit`, `release/dry-run`.
- Group related targets under a common prefix: `test/`, `run/`, `check/`, `release/`, `clean/`.
- Keep names short but descriptive.

### 2. Help Strings

Every target must include a `## comment` after the target definition for the `make help` output:

```makefile
.PHONY: my/target
my/target: check/venv ## One-line description of what this target does
	@$(POETRY) run my-command
```

### 3. Phony Declarations

All targets that do not produce a file must be declared `.PHONY`:

```makefile
.PHONY: test/unit
test/unit: check/venv ## Run unit tests only
	@$(POETRY) run pytest tests/unit/ -v
```

### 4. Dependencies

- Targets that need the virtualenv should depend on `check/venv`.
- Targets that need system tools should depend on `check/deps`.

### 5. Output

- Use the `print_header`, `print_success`, `print_info`, and `print_warning` macros for consistent output:

```makefile
.PHONY: my/target
my/target: check/venv ## Description
	$(call print_header,Running My Target)
	@$(POETRY) run some-command
	$(call print_success,My target completed)
```

### 6. Silence and Prefixing

- Prefix commands with `@` to suppress the command echo (show output only).
- Use `$(POETRY) run` for all Python commands to ensure the virtualenv is active.

### 7. Variables

- Use `?=` for overridable variables (e.g., `POETRY ?= poetry`).
- Use `:=` for computed variables (e.g., `VERSION := 0.3.0`).

## Makefile Structure

The Makefile is organized into clearly separated sections:

```text
1. Core Configuration     -- SHELL, variables, tool paths
2. Colors and Formatting  -- Terminal color codes and icons
3. Helper Functions       -- print_header, print_success, etc.
4. Dependency Checks      -- check/deps, check/venv
5. Installation           -- install
6. Running                -- run, run/init, run/version
7. Testing                -- test, test/unit, test/integration, test/cov
8. Code Quality           -- lint, lint/fix, format, typecheck, qa
9. Cleanup                -- clean, clean/all
10. Help                  -- help (default target)
```

New sections should be added in logical order and separated with the standard section header:

```makefile
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Section Name
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```
