# Claude Usage API

Query Claude Code subscription usage programmatically.

> **Note**: This API endpoint is undocumented and was discovered via reverse engineering. It may change without notice.
>
> **Platform**: macOS only. Linux/Windows credential storage differs - PRs welcome.

## Endpoint

```
GET https://api.anthropic.com/api/oauth/usage
```

## Authentication

OAuth tokens are stored in macOS Keychain under `Claude Code-credentials`.

### Retrieving the Token

```bash
TOKEN=$(security find-generic-password -s "Claude Code-credentials" -w | jq -r '.claudeAiOauth.accessToken')
```

## Required Headers

| Header           | Value                  |
|------------------|------------------------|
| `Authorization`  | `Bearer {accessToken}` |
| `anthropic-beta` | `oauth-2025-04-20`     |

The `anthropic-beta` header is **required** - requests without it will fail.

## Response

```json
{
    "five_hour": {
        "utilization": 4.0,
        "resets_at": "2026-01-29T00:59:59.944893+00:00"
    },
    "seven_day": {
        "utilization": 81.0,
        "resets_at": "2026-01-29T22:59:59.944924+00:00"
    },
    "seven_day_sonnet": {
        "utilization": 2.0,
        "resets_at": "2026-01-31T22:59:59.944937+00:00"
    },
    "seven_day_opus": null,
    "extra_usage": {
        "is_enabled": false,
        "monthly_limit": null,
        "used_credits": null,
        "utilization": null
    }
}
```

### Fields

| Field                          | Description                                         |
|--------------------------------|-----------------------------------------------------|
| `five_hour.utilization`        | Session usage percentage (resets every 5 hours)     |
| `seven_day.utilization`        | Weekly usage percentage (all models combined)       |
| `seven_day_sonnet.utilization` | Weekly Sonnet-specific usage percentage             |
| `seven_day_opus`               | Weekly Opus-specific usage (null if not applicable) |
| `extra_usage`                  | Additional usage for Max subscribers                |
| `resets_at`                    | ISO 8601 timestamp for quota reset                  |

## Example Script

```bash
#!/bin/bash
# claude-usage.sh - Get Claude Code usage percentages

set -e

TOKEN=$(security find-generic-password -s "Claude Code-credentials" -w | jq -r '.claudeAiOauth.accessToken')

if [ -z "$TOKEN" ] || [ "$TOKEN" = "null" ]; then
  echo "Error: Could not retrieve Claude token from Keychain" >&2
  exit 1
fi

curl -s "https://api.anthropic.com/api/oauth/usage" \
  -H "Authorization: Bearer $TOKEN" \
  -H "anthropic-beta: oauth-2025-04-20" | jq '{
    session: .five_hour.utilization,
    session_resets: .five_hour.resets_at,
    weekly_all: .seven_day.utilization,
    weekly_resets: .seven_day.resets_at,
    weekly_sonnet: .seven_day_sonnet.utilization
  }'
```

## Implementation for Ralph

### Pre-flight Check

```python
import subprocess
import json
import requests
from datetime import datetime, timezone


def get_claude_token() -> str | None:
    """Retrieve Claude OAuth token from macOS Keychain."""
    try:
        result = subprocess.run(
            ["security", "find-generic-password", "-s", "Claude Code-credentials", "-w"],
            capture_output=True,
            text=True,
            check=True
        )
        creds = json.loads(result.stdout)
        return creds.get("claudeAiOauth", {}).get("accessToken")
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        return None


def get_usage() -> dict | None:
    """Query Claude usage API."""
    token = get_claude_token()
    if not token:
        return None

    response = requests.get(
        "https://api.anthropic.com/api/oauth/usage",
        headers={
            "Authorization": f"Bearer {token}",
            "anthropic-beta": "oauth-2025-04-20"
        }
    )

    if response.status_code == 200:
        return response.json()
    return None


def check_usage_before_run(block_count: int, threshold: float = 80.0) -> bool:
    """
    Check if there's enough quota to run blocks.

    Returns True if safe to proceed, False if warning should be shown.
    """
    usage = get_usage()
    if not usage:
        return True  # Can't check, proceed anyway

    weekly = usage.get("seven_day", {}).get("utilization", 0)

    # Estimate: ~1-2% per block based on historical data
    estimated_consumption = block_count * 1.5
    projected_total = weekly + estimated_consumption

    if projected_total > 100:
        return False  # Will exceed limit

    if weekly > threshold:
        return False  # Already high, warn user

    return True
```

### Display Format

```
⚠️  Claude Usage Warning
├── Session:  4% (resets in 3h 28m)
├── Weekly:   81% (resets in 25h 30m)
└── Sonnet:   2%

Estimated consumption for 16 blocks: ~15-20%
Weekly budget after run: ~96-101% (MAY EXCEED)

Continue? [y/N]
```

## References

- [How to Show Claude Code Usage Limits in Your Statusline](https://codelynx.dev/posts/claude-code-usage-limits-statusline) -
  Original discovery
- [Claude Code Statusline Usage Tracker](https://github.com/hamed-elfayome/Claude-Code-Statusline-Usage-Tracker-MacOS) -
  macOS implementation
