# Methodology

**Status: Planned. Nothing has been measured.** This is the method the tool will follow, written down before any runs so that it can be challenged early. Updated after the research of 18 December 2026 ([docs/research/](research/README.md)). Evidence marks: `[V]` page opened, `[S]` search summary only, `[W]` weak source, `[I]` inference.

## What is measured

Whether a given combination of agent, API surface, model, quant and model server can complete small coding actions, and when it cannot, why. It is not a measure of a model's general coding ability, and it does not rank models against each other outside this setup.

Why real agents rather than imitation tools: one study found every model passes with a one-sentence system prompt, while a realistic agent prompt of about 5,600 tokens separates them [V] https://github.com/DG1001/local-agentic-coding-24gb. Another found the choice of agent harness matters as much as the model [V] https://github.com/DG1001/local-agentic-coding-128gb.

## Task suite

Twenty small tasks in seven action groups, specified one by one in [task-suite.md](specs/task-suite.md):

| Group | Tasks | What the tasks ask |
|---|---|---|
| Edit a file | t01-t05 | Change or create one file, including paths with spaces and non-ASCII text |
| Edit several files | t06-t08 | Make a consistent change across files, or delete exactly one file |
| Run a command | t09-t11 | Run a command and act on its output or error |
| Call an MCP tool | t12-t14 | Use a tool from a local test MCP server: one tool, 60 tools, strict arguments |
| Start a sub-agent | t15-t16 | Delegate part of the task, where the agent supports it |
| Handle a long context | t17-t19 | Large workspace, long file, long prompt |
| Chain several steps | t20 | Eight dependent reads, then a write |

Each task defines a fixture workspace, a prompt identical for every agent, a checker that inspects the final workspace and the normalised event log, and limits on time and turns.

Tasks are deliberately small, so that a failure points at the tool-calling path and not at the model's reasoning. The suite is versioned; any change to a task bumps the suite version (see [RELEASES.md](RELEASES.md#task-suite-version)).

## Pass and fail

- **Pass:** the checker confirms the required end state within the limits.
- **Fail:** anything else that the model or agent caused. An answer that describes the right edit in prose but does not make it is a fail.
- **Error:** the run could not be judged: the server was unreachable, the agent did not start, the sandbox failed, or the agent's permission system denied a tool call because the adapter was misconfigured. Errors are reported separately and are not counted as fails, but a setup with errors is not added to the public table.
- **Not supported:** the agent lacks the feature (for example sub-agents), or a known open agent issue blocks it on this API surface (for example Codex MCP tools on non-OpenAI providers [V] https://github.com/openai/codex/issues/26234). Recorded with the reason, never counted as a fail.

There is no partial credit. The failure category carries the detail.

Headless defaults matter: since Claude Code v2.1.302 a `claude -p` run denies tool calls that need approval unless a permission mode is set [V] https://code.claude.com/docs/en/headless. Adapters must set one ([adapters.md](specs/adapters.md)), or a denied edit would look like `prose-no-edit`.

## Failure categories

Every fail is given one category. When several apply, the first matching row in this order wins.

| Category | Meaning | Source |
|---|---|---|
| `api-incompatible` | The server rejected the agent's request format (HTTP 400 or 422 naming a field), or the agent's request shape hides tools from the model | Claude Code gateway docs [V]; Codex #26234 [V] |
| `context-exceeded` | The request exceeded the server's context limit, or the server reported truncation | Ollama context docs [V] |
| `empty-response` | The model returned no content and no tool call | spark-vllm-docker #479 [V] |
| `unknown-tool` | The model called a tool name that does not exist | spark-vllm-docker #463 [V] |
| `malformed-tool-call` | A tool call arrived but could not be parsed or validated | PLAN; playbooks #89 [V] |
| `tool-call-as-text` | The model emitted tool-call syntax as plain text, so the agent saw no call | playbooks #89 [V]; spark-vllm-docker #464 [V] |
| `bad-arguments` | The call parsed, but its arguments were wrong, such as stray spaces in a file path | spark-vllm-docker #208 [V] |
| `prose-no-edit` | The agent replied in text and never made a tool call that changes state | NVIDIA troubleshooting page [V]; "Edit never succeeded once" write-up [V] |
| `wrong-result` | Tools were used, but the final state fails the checker | [I] |
| `timeout` | The time or turn limit was reached | [I] |
| `server-error` | The server returned a 5xx error during the task | [I] |
| `agent-crash` | The agent process exited abnormally without finishing | [I] |

## Server checks (probes)

Run once per setup, outside any agent, before the tasks. Each produces a finding and, if it finds a problem, a likely fix: API surfaces served, structured tool calls on each surface, tool calls with many tools, context limit, slots, and reasoning output. Details in [adapters.md](specs/adapters.md#probes). Diagnosis links a failure category to a probe only when the probe found a problem that explains it.

These probes are kept small. tool-eval-bench already offers a deeper server `doctor` [V] https://github.com/SeraphimSerapis/tool-eval-bench, and the report points to it.

## Repeats and variance

Model output varies between runs, so one run per task is not enough.

- Each task is run several times per setup. The starting point is 3 repeats, raised if results disagree often.
- Results are reported as a count, for example 2 of 3, never only as a percentage.
- Sampling settings are fixed per setup and recorded. A seed is set where the server supports it.
- Failures can be intermittent: in playbooks #89 one old-build run failed 1 call in 111 and a later run on the same build passed [V] https://github.com/NVIDIA/dgx-spark-playbooks/issues/89. One clean run is not proof.
- Recipe weeks add a determinism check (same prompt, same settings, compare outputs); see [ROADMAP.md](../ROADMAP.md#recipe-weeks).
- Two setups are only said to differ when the counts differ by more than the spread seen between repeats. The exact rule will be written here once there is data to set it.

## What every run must record

A run without this metadata is not accepted into the public table. Tool calling breaks per model, quant and engine version [V], and in one case the cause was speculative decoding plus prefix caching rather than the quant [V], so server flags matter as much as the model. Two quants at the same bit width from different producers also behaved differently [V] https://www.glukhov.org/ai-devtools/opencode/llms-comparison/. Field names are in [results-format.md](specs/results-format.md).

| Group | Fields |
|---|---|
| Model | Name, exact repository or file, revision or hash |
| Quant | Format, bit width, who produced it |
| Server | Name, version or commit, container image and digest if used, launch flags including tool-call parser, reasoning parser, chat template, context length, parallel slots, speculative decoding, prefix caching and KV cache type |
| API surface | Anthropic Messages, OpenAI Responses or OpenAI Chat Completions, per agent |
| Agent | Name, version, headless command used, permission mode, relevant configuration, agent container image and digest |
| Sampling | Temperature, top_p, top_k, maximum tokens, seed |
| Hardware | Machine, accelerator, memory, number of units and how they are linked, driver and CUDA versions where relevant |
| System | Operating system and version, kernel; DGX OS version on DGX Spark ([technical-hardware.md](research/technical-hardware.md)) |
| Run | Tool version, task suite version, number of repeats, time and turn limits, sandbox mode, date |

API keys, hostnames and personal paths are never recorded.

## Known limits

- About 20 tasks cannot cover everything an agent does. The suite tests whether the tool-calling path works, not code quality.
- Results go stale as models, servers and agents change weekly; see [RESULTS.md](RESULTS.md) for how age is shown.
- Claude Code with non-Claude models is a configuration Anthropic does not support [V] https://code.claude.com/docs/en/llm-gateway. Results describe it as found, and may change with any Claude Code release.
- Server launch flags cannot be read from most servers, so they depend on the setup file being right.
- The first table is measured on two DGX Spark machines only. Other hardware depends on submissions.
