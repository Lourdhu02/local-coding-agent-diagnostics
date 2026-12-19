# codex

Adapter for Codex. Contract: [adapters.md](../../../../docs/specs/adapters.md#per-agent-to-confirm-in-milestone-1).

Will hold: the command builder for `codex exec --json --sandbox workspace-write --skip-git-repo-check`, a per-run `CODEX_HOME` with a custom Responses API provider, and the parser for its JSON Lines events (`item.*`, `turn.*`).

Known limit: MCP tools are not callable on non-OpenAI Responses providers ([openai/codex#26234](https://github.com/openai/codex/issues/26234)); MCP tasks are marked `not-supported` while it is open.
