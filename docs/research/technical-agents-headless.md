# Agents: headless mode, local endpoints and output

Checked on 18 December 2026. Versions move weekly; every run must record the agent version ([METHODOLOGY.md](../METHODOLOGY.md#what-every-run-must-record)).

## Summary

| Agent | Stars | Latest release | Headless command | API surface it needs | Structured output |
|---|---:|---|---|---|---|
| Claude Code | 159,555 | not checked | `claude -p` | Anthropic Messages (`/v1/messages`) | `--output-format json` or `stream-json` |
| OpenCode | 234,029 | v2.6.3, 17 Dec 2026 | `opencode run` | OpenAI Chat Completions through an OpenAI-compatible provider | `--format json` (newline-delimited JSON) |
| Codex | 139,009 | rust-v0.179.0, 17 Dec 2026 | `codex exec` | OpenAI Responses (`/v1/responses`) | `--json` (JSON Lines events) |

Stars and releases [V]: https://github.com/anthropics/claude-code, https://github.com/anomalyco/opencode, https://github.com/openai/codex.

## Claude Code

Headless use [V] https://code.claude.com/docs/en/headless:

- `-p` runs without the interactive interface. Exit code 0 on success and non-zero on failure; some failures, such as missing authentication, print as the result on stdout.
- `--output-format` takes `text`, `json` or `stream-json`. In `json`, check `is_error` before trusting `result`; an API error sets `is_error` while `subtype` can still read `success`.
- `stream-json` with `--verbose` emits one JSON event per line. Sub-agent messages carry a `parent_tool_use_id`, which lets a scorer see whether a sub-agent ran. The `system/init` event lists tools and MCP servers, and `mcp_server_errors` lists MCP entries that failed validation.
- `--bare` skips hooks, skills, MCP servers, memory and CLAUDE.md found on disk; context is passed by flags such as `--mcp-config` and `--settings`. The docs recommend it for scripted calls and say it will become the default for `-p`.
- Without `--bare`, `claude -p` runs a project's hooks and connects its `.mcp.json` servers with no trust prompt. A task fixture is therefore code that runs. [V] same page.
- Since v2.1.302, a `-p` run starts in Manual permission mode when nothing sets a mode, and calls that need approval are denied. `--permission-mode acceptEdits` or `--allowedTools` must be set, or a denied edit will look like a model failure. [V] same page.
- `--max-turns` was not seen on this page and needs checking in the CLI reference. [I]

Pointing it at a local server [V] https://code.claude.com/docs/en/llm-gateway-protocol:

- `ANTHROPIC_BASE_URL` selects the Anthropic Messages format. Required endpoint: `/v1/messages`; `/v1/messages/count_tokens` is optional, and without it Claude Code estimates tokens from characters.
- Claude Code sends `anthropic-beta` values and paired body fields. A server that rejects them returns 400. `CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS=1` stops them. These 400s are a separate failure class from model failures. [I]
- At startup it may call `GET /v1/models` for the model picker, with a 3-second timeout.
- Anthropic does not support routing Claude Code to non-Claude models through any gateway [V] https://code.claude.com/docs/en/llm-gateway. Results for Claude Code with local models measure an unsupported configuration that can change with any release. [I]
- LM Studio's guide also sets `CLAUDE_CODE_ATTRIBUTION_HEADER=0` [S] https://lmstudio.ai/docs/integrations/claude-code. vLLM's handler strips the attribution header from the system prompt to keep prefix caching [S] https://docs.vllm.ai/en/stable/api/vllm/entrypoints/anthropic/serving/.
- Ollama's guide sets `ANTHROPIC_AUTH_TOKEN=ollama`, `ANTHROPIC_API_KEY=""` and `ANTHROPIC_BASE_URL=http://localhost:11434` [V] https://docs.ollama.com/integrations/claude-code.
- Bare mode reads `ANTHROPIC_API_KEY` or an `apiKeyHelper` and ignores the claude.ai login [V] https://code.claude.com/docs/en/headless. Whether a placeholder key with a local base URL is enough must be confirmed in milestone 1. [I]

## OpenCode

[V] https://github.com/anomalyco/opencode/blob/HEAD/services/site/src/docs/content/cli/commands.mdx and the `run` handler source:

- `opencode run "<prompt>"` sends one message and prints the reply.
- Options seen: `--model`, `--agent`, `--continue`, `--session`, `--file`, `--format json` (newline-delimited JSON), `--auto` (approve permissions not explicitly denied; `--yolo` and `--dangerously-skip-permissions` map to the same switch), `--standalone` (private server for the run), `--title`, `--archived`, `--thinking`, `--worktree`, `--fork`.
- A run uses the shared background server when it is up and does not leave a new one running. `--standalone` avoids sharing state between task runs. [V]

Local providers [V] https://opencode.ai/docs/providers/:

- A custom provider uses OpenCode's OpenAI-compatible package with `settings.baseURL`, a `models` map, `capabilities.tools` and `limit.context` / `limit.output`.
- Built-in discovery: Ollama on port 11434, LM Studio on port 1234, vLLM on port 8000. vLLM discovery "cannot infer tool support", so discovered vLLM models start with tools off. A tool-calling failure caused by this is a configuration error, not a model failure. [I]
- The config format changed in the v2 line; the older `@ai-sdk/openai-compatible` examples on third-party pages are out of date. [I]

## Codex

[V] https://learn.chatgpt.com/docs/non-interactive-mode (redirect target of developers.openai.com/codex/noninteractive):

- `codex exec` runs non-interactively. `--json` streams JSON Lines events: `thread.started`, `turn.started`, `turn.completed`, `turn.failed`, `error`, and `item.*` events whose items include agent messages, reasoning, command executions, file changes and MCP tool calls.
- `--sandbox` defaults to read-only; `workspace-write` is needed for edits. `--full-auto` is no longer supported.
- `--skip-git-repo-check` allows running outside a Git repository; `--ephemeral` keeps session files off disk; `-o` writes the final message to a file; `--ignore-user-config` skips `$CODEX_HOME/config.toml`.
- An MCP server marked `required = true` that fails to start makes `codex exec` exit with an error.

Local providers [V] https://learn.chatgpt.com/docs/config-file/config-advanced:

- `--oss` with `--local-provider ollama` or `lmstudio`, or a custom `[model_providers.<id>]` table with `base_url` and `env_key`. In `codex exec`, if no local provider is chosen, it exits with an error.
- Chat Completions support was deprecated in December 2025 and removed in early 2026; `wire_api = "chat"` is now a config load error [V] https://github.com/openai/codex/discussions/7782, https://github.com/openai/codex/issues/41816. **Codex works only with servers that serve `/v1/responses`.**
- MCP tools are wrapped in a namespace that non-OpenAI Responses servers pass through or reject, so the model never sees them [V] https://github.com/openai/codex/issues/26234 (open, 54 reactions). The MCP task will fail for Codex on local servers for a reason outside the model. It must be labelled as a known agent issue, not counted against the model. [I]
- Resuming or handing off to third-party Responses providers fails on an unsupported `compaction` item [V] https://github.com/openai/codex/issues/45393.

## Other agents with a headless mode

| Agent | Stars | Headless | Local endpoint | Mark |
|---|---:|---|---|---|
| Qwen Code | 31,451 | `qwen -p "..."` | OpenAI, Anthropic, Gemini APIs; Ollama and vLLM named | [V] https://github.com/QwenLM/qwen-code |
| Cline CLI | 72,254 (whole repo) | Headless CLI for CI | Ollama, LM Studio, any OpenAI-compatible API | [V] https://github.com/cline/cline |
| Goose | 57,834 | `goose run -t` or `-i file` | Provider set by config | [S] https://goose-docs.ai/docs/tutorials/headless-goose |
| Crush | 29,757 | `crush run` | `openai-compat` provider type | [S] https://mintlify.com/charmbracelet/crush/cli/run |
| Aider | 50,510 | `--message` | OpenAI-compatible | Last release v0.86.0 on 9 August 2025; last push 22 May 2026 [V] https://github.com/Aider-AI/aider |

Harbor already has adapters for all of these [V] https://github.com/harbor-framework/harbor/tree/main/src/harbor/agents/installed.

## What this settles

- All three planned agents have a documented headless mode and a documented way to reach a custom endpoint. [V]
- Codex is feasible only on servers with `/v1/responses`, and its MCP path is broken on non-OpenAI providers today. [V]
- The table needs an **API surface** column, because each agent reaches the same server through different endpoint code. [I]
- Every adapter must set a non-interactive permission mode, isolate the agent's config directory, and skip on-disk project config, or results are wrong. [I]
- v0.1 agents: Claude Code, OpenCode and Codex, recorded in [ADR 0007](../adr/0007-agents-supported-in-v0-1.md). Qwen Code is the first candidate after v0.1. [I]
