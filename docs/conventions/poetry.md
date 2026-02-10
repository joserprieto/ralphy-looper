# Poetry — Dependency Management

## Why Poetry?

Ralphy Looper uses [Poetry](https://python-poetry.org/) for dependency management and packaging. Poetry provides:

- Deterministic builds via `poetry.lock`
- Separation of runtime and development dependencies
- Virtual environment management
- PEP 517-compliant packaging (`pyproject.toml`)

## Required Configuration

Contributors must set this Poetry configuration locally:

```bash
poetry config virtualenvs.in-project true
```

This creates the virtual environment inside the project directory (`.venv/`), which:

- Is auto-detected by IDEs (IntelliJ, VS Code)
- Keeps each project isolated
- Is excluded from version control via `.gitignore`

## Setup

```bash
# 1. Ensure Python 3.11+ is available (via mise or system)
python --version  # Should show 3.11.x+

# 2. Install Poetry (if not already installed)
pip install poetry

# 3. Set in-project virtualenvs
poetry config virtualenvs.in-project true

# 4. Install project dependencies
poetry install

# 5. Verify
poetry run ralph version
```

## Daily Usage

```bash
# Run any project command through Poetry
poetry run ralph run ralph.yaml
poetry run pytest
poetry run mypy ralph/

# Or use the Makefile (which wraps poetry run)
make test
make lint
make qa
```

## Adding Dependencies

```bash
# Runtime dependency
poetry add <package>

# Development dependency
poetry add --group dev <package>

# After adding, commit both files
git add pyproject.toml poetry.lock
git commit -m "build(deps): add <package>"
```

## Relationship with mise

| Tool | Manages | Config File |
|------|---------|-------------|
| **mise** | Python/Node runtime versions | `mise.toml` |
| **Poetry** | Python package dependencies and virtualenv | `pyproject.toml`, `poetry.lock` |

They work together:

1. `mise install` provides Python 3.11 and Node 22
2. `poetry install` creates `.venv/` and installs dependencies using that Python

## CI Configuration

The CI workflow (`ci.yml`) mirrors the local setup:

```yaml
- name: Install Poetry
  uses: snok/install-poetry@v1
  with:
    virtualenvs-create: true
    virtualenvs-in-project: true

- name: Cache Poetry virtualenv
  uses: actions/cache@v4
  with:
    path: .venv
    key: venv-${{ runner.os }}-py3.11-${{ hashFiles('poetry.lock') }}
```

## Known Caveats

### Renaming the project directory

Python virtualenvs hardcode the absolute path in script shebangs. If you rename or move the project directory, the `.venv/` breaks. Fix:

```bash
rm -rf .venv
poetry install
```

### poetry.lock conflicts

When merging branches that both modified `poetry.lock`, resolve by regenerating:

```bash
git checkout --theirs poetry.lock
poetry lock
```
