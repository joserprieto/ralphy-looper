# Multi-Account Support

Claude Code supports multiple accounts on the same machine using separate configuration directories.

> **Platform**: macOS only (uses Keychain). Linux/Windows credential storage differs - PRs welcome.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     macOS Keychain                          │
├─────────────────────────────────────────────────────────────┤
│  Claude Code-credentials           → default account        │
│  Claude Code-credentials-7ebbb7e0  → alternate account      │
│  Claude Code-credentials-{hash}    → other accounts...      │
└─────────────────────────────────────────────────────────────┘
                              ▲
                              │ sha256(path)[:8]
                              │
┌─────────────────────────────────────────────────────────────┐
│                   Config Directories                         │
├─────────────────────────────────────────────────────────────┤
│  ~/.claude/                        → default                 │
│  ~/.claude-account-work/           → work account           │
│  ~/.claude-account-personal/       → personal account       │
└─────────────────────────────────────────────────────────────┘
```

## Keychain Naming Pattern

| Directory              | Keychain Service Name                        |
|------------------------|----------------------------------------------|
| `~/.claude/` (default) | `Claude Code-credentials`                    |
| Custom directory       | `Claude Code-credentials-{sha256(path)[:8]}` |

### Hash Calculation

```bash
# For ~/.claude-account-work/
echo -n "/Users/yourname/.claude-account-work" | shasum -a 256 | head -c 8
# → e.g., "a1b2c3d4"
# Keychain entry: "Claude Code-credentials-a1b2c3d4"
```

## Finding Account Information

### Email Address

The email is stored in the config file, NOT in the Keychain:

```bash
# Default account
cat ~/.claude/.claude.json | jq -r '.oauthAccount.emailAddress'

# Alternate account
cat ~/.claude-account-work/.claude.json | jq -r '.oauthAccount.emailAddress'
```

### Account UUID

```bash
cat ~/.claude/.claude.json | jq -r '.oauthAccount.accountUuid'
```

## Switching Accounts

### Environment Variable

```bash
# Use alternate account
CLAUDE_CONFIG_DIR=~/.claude-account-work claude -p "hello"

# Use with Ralph
CLAUDE_CONFIG_DIR=~/.claude-account-work ralph run ralph.yaml
```

### Alias

```bash
# In ~/.bashrc or ~/.zshrc
alias claude-work='CLAUDE_CONFIG_DIR=~/.claude-account-work claude'
alias ralph-work='CLAUDE_CONFIG_DIR=~/.claude-account-work ralph'
```

## Multi-Account Usage Script

```bash
#!/bin/bash
# claude-usage-all.sh - Get usage for all Claude accounts

get_usage() {
  local dir=$1

  if [ ! -f "$dir/.claude.json" ]; then
    return
  fi

  local email=$(cat "$dir/.claude.json" | jq -r '.oauthAccount.emailAddress // "unknown"')
  local suffix=""

  if [ "$dir" != "$HOME/.claude" ]; then
    suffix="-$(echo -n "$dir" | shasum -a 256 | head -c 8)"
  fi

  local token=$(security find-generic-password -s "Claude Code-credentials$suffix" -w 2>/dev/null | jq -r '.claudeAiOauth.accessToken')

  if [ -n "$token" ] && [ "$token" != "null" ]; then
    echo "━━━ $email ━━━"
    curl -s "https://api.anthropic.com/api/oauth/usage" \
      -H "Authorization: Bearer $token" \
      -H "anthropic-beta: oauth-2025-04-20" | jq -r '
        "  Session: \(.five_hour.utilization // 0)%",
        "  Weekly:  \(.seven_day.utilization // 0)%",
        "  Sonnet:  \(.seven_day_sonnet.utilization // 0)%"
      '
    echo ""
  else
    echo "━━━ $email ━━━"
    echo "  (token expired or not found)"
    echo ""
  fi
}

echo "Claude Code Account Usage"
echo "========================="
echo ""

# Default account
get_usage "$HOME/.claude"

# Find all alternate accounts
for dir in "$HOME"/.claude-account-*; do
  if [ -d "$dir" ]; then
    get_usage "$dir"
  fi
done
```

## Implementation for Ralph

### Proposed CLI Flags

```bash
# Specify config directory
ralph run ralph.yaml --claude-config-dir ~/.claude-account-work

# Auto-select account with most available quota
ralph run ralph.yaml --auto-select-account

# List available accounts
ralph accounts list

# Show usage for all accounts
ralph accounts usage
```

### Python Implementation

```python
import os
import subprocess
import json
from pathlib import Path
from dataclasses import dataclass

@dataclass
class ClaudeAccount:
    config_dir: Path
    email: str
    keychain_service: str

def discover_accounts() -> list[ClaudeAccount]:
    """Find all Claude accounts on this machine."""
    accounts = []
    home = Path.home()

    # Default account
    default_config = home / ".claude"
    if (default_config / ".claude.json").exists():
        accounts.append(_load_account(default_config, is_default=True))

    # Alternate accounts
    for path in home.glob(".claude-account-*"):
        if path.is_dir() and (path / ".claude.json").exists():
            accounts.append(_load_account(path, is_default=False))

    return accounts

def _load_account(config_dir: Path, is_default: bool) -> ClaudeAccount:
    """Load account info from config directory."""
    config_file = config_dir / ".claude.json"
    with open(config_file) as f:
        config = json.load(f)

    email = config.get("oauthAccount", {}).get("emailAddress", "unknown")

    if is_default:
        keychain_service = "Claude Code-credentials"
    else:
        # Calculate hash suffix
        import hashlib
        path_hash = hashlib.sha256(str(config_dir).encode()).hexdigest()[:8]
        keychain_service = f"Claude Code-credentials-{path_hash}"

    return ClaudeAccount(
        config_dir=config_dir,
        email=email,
        keychain_service=keychain_service
    )

def get_best_account(accounts: list[ClaudeAccount]) -> ClaudeAccount | None:
    """Select account with lowest weekly usage."""
    best = None
    best_usage = 100.0

    for account in accounts:
        usage = get_account_usage(account)
        if usage and usage.get("seven_day", {}).get("utilization", 100) < best_usage:
            best = account
            best_usage = usage["seven_day"]["utilization"]

    return best
```

## Security Notes

- OAuth tokens in Keychain are protected by macOS security
- Tokens may expire and require re-authentication via `claude` CLI
- Never log or expose tokens in error messages
- The `anthropic-beta` header version may change in future releases
