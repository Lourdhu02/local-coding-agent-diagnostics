# claude_code

Adapter for Claude Code. Contract: [adapters.md](../../../../docs/specs/adapters.md#per-agent-to-confirm-in-milestone-1).

Will hold: the command builder for `claude -p --bare`, environment for the Anthropic Messages base URL, fresh config directory per run, permission settings, MCP config, and the parser that maps `stream-json` events to the normalised event log.

To confirm in milestone 1: placeholder key in bare mode; whether `CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS` is needed per server; sub-agent detection through `parent_tool_use_id`.
