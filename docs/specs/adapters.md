# Adapter contracts

**Status: Draft, v0.1.** Facts behind each row are in [technical-agents-headless.md](../research/technical-agents-headless.md) and [technical-servers-tool-calling.md](../research/technical-servers-tool-calling.md). Every agent-specific setting below must be confirmed in milestone 1.

## Agent adapter

### Duties

Every agent adapter must:

| Duty | Requirement |
|---|---|
| Detect | Report whether the agent is installed in the sandbox image or on the host, and its exact version |
| Declare capabilities | Which API surface it needs, whether it supports MCP, sub-agents and a turn limit |
| Isolate configuration | Write a fresh configuration directory per task run; never read or write the user's global agent configuration |
| Point at the server | Set the base URL and model through that fresh configuration or environment; set a placeholder key where the agent demands one |
| Set permissions | Choose a mode where file edits and shell commands in the workspace are allowed without prompts, so a denied permission is never scored as a model failure |
| Skip project config | Ensure the agent does not load hooks, MCP servers or instructions from the workspace |
| Attach MCP | For MCP tasks, register the test MCP server through the agent's own mechanism |
| Start | Build the command line and environment, start the process in the workspace, enforce limits |
| Capture | Collect stdout, stderr, the structured event stream and exit code |
| Normalise | Map the event stream to the normalised event log in [results-format.md](results-format.md#normalised-event-log) |
| Classify agent errors | Separate agent start failures and API format rejections from model behaviour |

### Per agent (to confirm in milestone 1)

| Item | Claude Code | OpenCode | Codex |
|---|---|---|---|
| Headless command | `claude -p` with `--bare` | `opencode run --standalone` | `codex exec` |
| API surface | Anthropic Messages | OpenAI Chat Completions | OpenAI Responses |
| Base URL setting | `ANTHROPIC_BASE_URL` (server root, no `/v1`) | custom provider `settings.baseURL` (with `/v1`) | `[model_providers.<id>]` `base_url`, or `--oss` with `--local-provider` |
| Model setting | `--model` or `ANTHROPIC_MODEL` | `--model provider/model` | `-m` or config `model` |
| Key | `ANTHROPIC_API_KEY` placeholder in bare mode | none for local providers | `env_key` placeholder |
| Config isolation | `CLAUDE_CONFIG_DIR` per run | a config file per run passed to the run | `CODEX_HOME` per run with `--ignore-user-config` |
| Permissions | `--permission-mode acceptEdits` plus `--allowedTools` for Bash and MCP | `--auto` | `--sandbox workspace-write`, `--skip-git-repo-check` |
| Event stream | `--output-format stream-json --verbose` | `--format json` | `--json` |
| Sub-agents | Yes; `parent_tool_use_id` marks them | Yes, through agents (to confirm) | To confirm |
| MCP | `--mcp-config` | provider config | `mcp_servers` in config; broken on non-OpenAI Responses providers (issue #26234) |
| Extra settings | `CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS=1` when the server rejects beta fields, recorded as a setting | `capabilities.tools` must be on for vLLM discovery | none known |

### Exit and error mapping

| Observation | Outcome and category |
|---|---|
| Process could not start | `error`, `agent-crash` with evidence "did not start" |
| HTTP 400 or 422 from the server naming a request field | `fail`, `api-incompatible` |
| Connection refused or DNS failure to the server | `error`, not a category; the run is incomplete |
| Process killed at the time limit | `fail`, `timeout` |
| Process exits non-zero after tool calls | judged by the checker, category `agent-crash` only if the checker fails and the log ends without an `end` event |
| A tool call denied by the agent's permission system | `error`; the adapter is misconfigured, never a model failure |

## Server adapter

### Duties

| Duty | Requirement |
|---|---|
| Identify | Server kind and version from what the server exposes |
| List surfaces | Which of `/v1/chat/completions`, `/v1/responses`, `/v1/messages` answer a minimal request |
| Describe the model | Model name, context length and slots where the server exposes them |
| Read the template | Chat template and its capabilities where exposed (llama.cpp `/props`) |
| Provide probes | The server checks below, each sending only small requests |
| Never control | Never start, stop, reload or reconfigure the server ([ADR 0003](../adr/0003-talk-only-to-model-server-address.md)) |

### Probes

| Probe | What it sends | Finding when it fails | Likely fix wording |
|---|---|---|---|
| API surfaces | One minimal request per surface | Surface missing for an agent that needs it | Use a server version that serves it, or another server |
| Structured tool calls | One request with one tool and a prompt that requires it, on each surface | Call returned as text in content | Enable the tool-call parser that matches the model family |
| Many tools | Same with 60 tools | Text or malformed call only at the larger size | Compare with fewer tools; check speculative decoding and prefix caching settings and the server version |
| Context limit | Reads the limit; compares with the largest task prompt plus the agent's system prompt | Limit below what tasks need | Raise the context length setting |
| Slots | Reads slot count where exposed | Fewer slots than the agent's parallel requests | Raise the slot setting or run one task at a time |
| Reasoning output | One request to a reasoning model | Empty content with no tool call | Check the reasoning parser setting |

The report links to tool-eval-bench for deeper server testing rather than repeating it ([competitors.md](../research/competitors.md#what-this-means-for-the-plan)).

### Per server (v0.1)

| Item | vLLM | llama.cpp | Ollama |
|---|---|---|---|
| Surfaces | all three | all three; tools need `--jinja` | all three, Anthropic subset |
| Version | `GET /version` | to confirm | to confirm |
| Context and slots | `GET /v1/models` (to confirm) | `GET /props` | to confirm |
| Template | not exposed | `GET /props` | to confirm |
| Status in v0.1 | first table | first table | supported if time allows |
