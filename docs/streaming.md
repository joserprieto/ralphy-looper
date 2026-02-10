# Stream-JSON Output Mode

Ralph supports Claude CLI's structured JSON streaming output for real-time progressive
display and rich execution metadata capture.

## Overview

By default, Ralph reads backend output as plain text (`output_format: "text"`). When
using the Claude backend, you can enable `stream-json` mode to get:

- **Real-time text streaming** — Token-by-token progressive output display
- **Execution metadata** — Model name, token counts, cost, duration, and tool usage
- **Structured logging** — Metadata section appended to iteration log files

## Enabling Stream-JSON

Add `output_format: "stream-json"` to your backend configuration:

```yaml
backend:
  name: "claude"
  output_format: "stream-json"
```

That's it. Ralph will automatically add the necessary Claude CLI flags
(`--output-format stream-json --verbose`) when building the command.

## How It Works

When stream-json is enabled, Claude CLI emits NDJSON (newline-delimited JSON) events:

```
{"type":"system","subtype":"init","model":"claude-sonnet-4-5","tools":["Read","Edit"]}
{"type":"stream_event","event":{"type":"content_block_delta","delta":{"type":"text_delta","text":"Hello"}}}
{"type":"stream_event","event":{"type":"content_block_delta","delta":{"type":"text_delta","text":" world"}}}
{"type":"assistant","message":{"content":[...],"usage":{"input_tokens":100,"output_tokens":50}}}
{"type":"result","subtype":"success","cost_usd":0.05,"duration_ms":5000,"num_turns":3}
```

Ralph parses these events and:

1. **Displays text deltas** in real time (same experience as plain text mode)
2. **Accumulates metadata** (tokens, cost, tools) across the execution
3. **Writes metadata to log files** after each iteration

## Iteration Log Metadata

When stream-json is active, iteration log files include an additional metadata section:

```
================================================================================
[EXECUTION METADATA]
Model:         claude-sonnet-4-5
Tokens:        1234 in / 567 out
Cost:          $0.05
API Duration:  5200ms
Turns:         3
Tools Used:    Read, Edit, Bash
================================================================================
```

## Compatibility

| Feature | `text` mode | `stream-json` mode |
|---------|-------------|---------------------|
| Real-time output | Line-by-line | Token-by-token |
| Signal detection | Works | Works |
| `--quiet` flag | Suppresses output | Suppresses output |
| Execution metadata | Not available | Available in logs |
| Backend support | All backends | Claude only |

### Fallback Behavior

- If a line cannot be parsed as JSON, it is treated as plain text (no data loss)
- Non-Claude backends ignore the `output_format` setting
- Setting `output_format: "stream-json"` with a non-Claude backend has no effect

## Example Configuration

```yaml
version: "1.0.0"

orchestrator:
  max_iterations: 50
  iteration_delay_seconds: 2

backend:
  name: "claude"
  output_format: "stream-json"

phases:
  - id: "phase-01"
    name: "Implementation"
    prompt: "prompts/phase-01.md"
```

## Limitations

- **Claude-only**: Stream-JSON is specific to the Claude CLI. Other backends (Gemini, Codex)
  do not support this output format.
- **Format may change**: The Claude CLI NDJSON format is not formally versioned. Future CLI
  updates may change the event structure.
- **No bidirectional streaming**: This is output-only. Bidirectional stream-JSON
  (sending responses back to Claude) is planned for v0.8.0.
