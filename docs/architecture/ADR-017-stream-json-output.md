# ADR-017: Stream-JSON Output Parsing

**Status**: Amended by [ADR-019](ADR-019-strategy-output-processing.md), [ADR-020](ADR-020-stream-events-adapters-layer.md)
**Date**: 2026-02-09
**Amended**: 2026-02-09 (v0.7.0 -- Strategy replaces Template Method; types relocated to adapters)
**Deciders**: Ralph Genesis Team

## Context

Ralph v0.5.0 introduced real-time output streaming by reading stdout line-by-line via
`async for raw_line in process.stdout`. However, the plain-text `-p` mode from Claude CLI
treats all output as opaque text, losing structured information about:

- Token usage (input/output tokens per turn)
- Cost tracking (USD per execution)
- API duration and turn count
- Tool use events (which tools the backend invoked)
- Model identification

Claude CLI supports `--output-format stream-json --verbose` which emits NDJSON (newline-
delimited JSON) events providing all this structured data while maintaining real-time
progressive output via text delta events.

## Decision

### `_process_output_line()` hook in BaseBackend

Add a protected method `_process_output_line(raw_line: str) -> str` to `BaseBackend` that
acts as a Template Method hook. The default implementation returns the raw line unchanged
(identity function). Subclasses override it for custom parsing.

The `execute()` method's stdout reading loop calls this hook for every line:

```python
async for raw_line in process.stdout:
    line = raw_line.decode(errors="replace")
    display = self._process_output_line(line)  # HOOK
    if display:
        stdout_chunks.append(display)
```

### ClaudeBackend overrides for stream-json

When `output_format == "stream-json"`, `ClaudeBackend`:

1. **`build_command()`** — Adds `--output-format stream-json --verbose` flags
2. **`_process_output_line()`** — Parses NDJSON events:
   - `TextDeltaEvent` → returns extracted text (displayed to user)
   - `SystemInitEvent` → captures model name, available tools; returns ""
   - `AssistantMessageEvent` → accumulates token usage, tool uses; returns ""
   - `ResultEvent` → builds `ExecutionMetadata` from accumulated state; returns ""
   - Malformed JSON → returns raw line (graceful fallback)
3. **`execute()`** — Resets stream state before each run via `_reset_stream_state()`

### Typed event dataclasses in ports layer

Frozen dataclasses in `ralph/ports/stream_events.py`:

- `StreamEvent` (base) — `event_type`, `raw`
- `SystemInitEvent` — `model`, `session_id`, `tools`
- `TextDeltaEvent` — `text`
- `AssistantMessageEvent` — `text_content`, `tool_uses`, `input_tokens`, `output_tokens`
- `ResultEvent` — `cost_usd`, `duration_ms`, `num_turns`, `is_error`
- `ExecutionMetadata` — Aggregated: `model`, `input_tokens`, `output_tokens`, `cost_usd`, `duration_api_ms`, `num_turns`, `tool_uses`

Pure function `parse_stream_line(line: str) -> StreamEvent | None` routes by `data["type"]`.

### Metadata access via duck typing

The orchestrator extracts metadata without coupling to ClaudeBackend:

```python
metadata = getattr(self._backend, 'execution_metadata', None)
```

This preserves `BackendPort` protocol compatibility — backends without stream-json support
simply don't have the attribute.

### Config opt-in

New field `backend.output_format: "text" | "stream-json"` (default: `"text"`) in the YAML
config, validated by the Anti-Corruption Layer.

### Metadata in iteration logs

When `execution_metadata` is present, `format_log_content()` appends a structured section:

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

## Alternatives Considered

### Override `execute()` entirely in ClaudeBackend

Would duplicate process management code (subprocess creation, timeout handling, graceful
kill). The hook approach reuses all of `BaseBackend.execute()` while only customizing line
processing.

### Add `on_event` callback to BackendPort protocol

Would change the protocol signature, breaking all existing backends. Duck typing with
`getattr` preserves backward compatibility.

### Parse stream-json in the orchestrator layer

Would leak transport concerns into business logic. Keeping parsing in the adapter
(ClaudeBackend) maintains hexagonal boundaries.

## Consequences

### Positive

- Real-time token streaming from Claude with no buffering delay
- Structured execution metadata (cost, tokens, duration, tools) in iteration logs
- Fully backward compatible — `output_format: "text"` is the default
- Graceful degradation — malformed JSON lines treated as plain text
- Other backends unaffected — hook returns identity by default

### Negative

- Coupled to Claude CLI's NDJSON format (may change between versions)
- Stream-json only available for Claude backend currently
- Slight parsing overhead per line in stream-json mode (negligible)
