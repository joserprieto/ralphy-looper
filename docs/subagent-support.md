# Subagent Support in Headless Mode

How Claude Code's Task tool (subagent spawning) works in headless/non-interactive mode.

> **Status**: Research complete. Implementation pending.

## Overview

Claude Code can spawn subagents via the `Task` tool even when running in headless mode (`claude -p`). This enables
multi-agent patterns where the main agent delegates work to specialized subagents.

## Key Findings

### It Works, But With Caveats

| Feature                           | Status   | Notes                            |
|-----------------------------------|----------|----------------------------------|
| Task tool available               | Yes      | Works in `-p` mode               |
| Interactive permissions           | No       | Cannot prompt user mid-execution |
| Pre-approval required             | Yes      | Must use `--allowedTools`        |
| MCP tools in background subagents | No       | Not available                    |
| Turn limits                       | Enforced | Max iterations before timeout    |

### Required Configuration

For subagents to work reliably in headless mode:

```bash
claude -p "your prompt here" \
  --allowedTools "Task,Read,Edit,Bash,Grep,Glob,Write" \
  --output-format json
```

**Critical**: The `--allowedTools` must include:

- `Task` - Required to spawn subagents
- All tools the subagent might need (Read, Edit, Bash, etc.)

### Failure Modes

1. **Missing tool permission**: If a subagent needs a tool not in `--allowedTools`, that specific tool call fails
   silently but the subagent continues
2. **No clarification possible**: Subagents cannot ask the user questions
3. **Background vs foreground**: Background subagents have stricter limitations

## Model Inheritance

By default, subagents inherit the model from the parent agent. To use different models:

```
# In the prompt, instruct the agent:
"Use a haiku subagent for codebase exploration, then implement the solution yourself."
```

The `Task` tool accepts a `model` parameter:

- `sonnet` - Claude Sonnet
- `opus` - Claude Opus
- `haiku` - Claude Haiku

## Implications for Ralph

### Current Behavior

Ralph launches Claude with:

```bash
claude -p "{prompt}" --output-format json
```

If the prompt instructs Claude to use subagents, it may or may not work depending on tool permissions.

### Recommended Changes

1. **Add `--allowedTools` flag** to claude invocation:

   ```python
   ALLOWED_TOOLS = "Task,Read,Edit,Write,Bash,Grep,Glob,WebFetch,WebSearch"

   cmd = [
       "claude", "-p", prompt,
       "--allowedTools", ALLOWED_TOOLS,
       "--output-format", "json"
   ]
   ```

2. **Document subagent usage in prompts**:

   ```markdown
   ## Execution Strategy

   You may use subagents for:
   - Codebase exploration (use haiku model)
   - Parallel file analysis
   - Independent subtasks

   Note: Subagents cannot ask clarifying questions.
   ```

3. **Consider model selection**:
    - Main agent: Opus (best reasoning for task decomposition)
    - Exploration subagents: Haiku (fast, cheap)
    - Implementation subagents: Opus (quality code)

## Cost Considerations

Using subagents affects token consumption:

| Pattern                         | Token Usage                | Cost Impact |
|---------------------------------|----------------------------|-------------|
| Single agent, long context      | High (context accumulates) | Medium      |
| Main + exploration subagents    | Medium (fresh contexts)    | Lower       |
| Main + implementation subagents | Medium-High                | Similar     |

Fresh context in subagents can actually **reduce** total token usage compared to a single long-running agent with
degraded context.

## Configuration Options

### Minimal (current behavior)

```bash
claude -p "{prompt}" --output-format json
```

- Subagents may fail if they need unapproved tools

### Recommended

```bash
claude -p "{prompt}" \
  --allowedTools "Task,Read,Edit,Write,Bash,Grep,Glob" \
  --output-format json
```

- Subagents work for most coding tasks

### Full Access

```bash
claude -p "{prompt}" \
  --allowedTools "Task,Read,Edit,Write,Bash,Grep,Glob,WebFetch,WebSearch,NotebookEdit" \
  --output-format json
```

- Subagents can do anything the main agent can

## Implementation Checklist

- [ ] Add `--allowedTools` parameter to `ClaudeRunner`
- [ ] Make allowed tools configurable via `ralph.yaml`
- [ ] Document subagent patterns in prompt templates
- [ ] Add `--enable-subagents` flag (sets appropriate allowedTools)
- [ ] Test subagent spawning in headless mode
- [ ] Measure token consumption with/without subagents

## References

- [Claude Code Headless Mode](https://code.claude.com/docs/en/headless.md)
- [Claude Code Subagents](https://code.claude.com/docs/en/sub-agents.md)
- [Task Tool Documentation](https://dev.to/bhaidar/the-task-tool-claude-codes-agent-orchestration-system-4bf2)

---

_Added: 2026-01-31_
_Context: Discovered during discussion about multi-agent orchestration patterns_
