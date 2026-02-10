# mise — Python Version Management

## What is mise?

[mise](https://mise.jdx.dev/) (formerly `rtx`) is a polyglot dev tool version manager and successor to
[asdf](https://asdf-vm.com/). It ensures all contributors use the same Python version regardless of their local setup.

## Why We Use It

Ralph requires Python 3.11+. Without version pinning, contributors might use different Python versions, leading to
subtle compatibility issues. `mise.toml` pins the exact version:

```toml
[tools]
python = "3.11"
```

This guarantees that `python` resolves to 3.11.x for everyone working on this project.

## Installation

```bash
# macOS (recommended)
brew install mise

# Linux / macOS (alternative)
curl https://mise.jdx.dev/install.sh | sh
```

## Activation

Add to your shell profile (`~/.bashrc`, `~/.zshrc`, etc.):

```bash
eval "$(mise activate bash)"   # bash
eval "$(mise activate zsh)"    # zsh
eval "$(mise activate fish)"   # fish
```

## Usage

```bash
# Install the pinned Python version (reads mise.toml)
mise install

# Verify
python --version  # Should show 3.11.x
```

mise automatically activates the correct Python version when you `cd` into the project directory.

## Relationship with Poetry

| Tool | Manages |
|------|---------|
| **mise** | Python runtime version (3.11) |
| **Poetry** | Python package dependencies (`pyproject.toml`) |

They are complementary:

1. `mise install` provides the correct Python 3.11 runtime
2. `poetry install` installs project dependencies into a virtualenv using that Python

## Alternatives

| Tool | Notes |
|------|-------|
| [pyenv](https://github.com/pyenv/pyenv) | Python-only version manager. mise is a drop-in replacement. |
| [asdf](https://asdf-vm.com/) | Polyglot predecessor. mise is compatible with `.tool-versions` files. |
| System Python | Not recommended — version varies across machines and OS updates. |

## Is mise Required?

No. If you already have Python 3.11+ installed, you can skip mise entirely. It is a convenience tool, not a hard
dependency. The important thing is that `python --version` shows 3.11.x or higher when working on this project.
