# Local Coding Agent Diagnostics

**Role:** your own LLM project, for stars and visibility.
**Size:** about 70 hours for the first version, plus up to four recipe weeks of about 8 hours each.
**Schedule:** build weeks 17-28, launch week 29. Recipe weeks can fall anywhere from week 9.

## What it is

People connect coding agents such as Claude Code, Codex and OpenCode to open models running on their own machines, and the agent then fails in ways that are hard to diagnose: it writes prose and never edits a file, or its tool calls arrive malformed.

This tool runs each agent through 20 small fixed tasks against your local model server, reports which actions fail, names the likely fix, and adds the result to a public table of model, compression level (quant), server, API surface and agent, measured on your two DGX Sparks. Planned package and command name: `local-agent-doctor`.

## Why there is a gap

- Tool calling breaks differently for each model, quant, server version and server flag.
- A few small repositories already run real agents against local models and quants, and Harbor can run the three agents against any endpoint. None of them is a tool a user runs on their own setup that classifies each failure per action and links it to a server setting. See [docs/research/competitors.md](docs/research/competitors.md).
- The gap is narrower than first thought. The project must win on diagnosis and reproducibility, not on being first to measure.

## Why you

- Two machines with 128 GB each let you fill a table that people with one graphics card cannot, including the largest open models.
- It reuses the server adapters, SQLite result store and report generator from project 01. The server adapters must be extended for the Anthropic Messages and Responses APIs that coding agents use.
- The tool reaches the server only by address. With containers for sandboxing, it runs wherever Docker and the agent run.

## First version checklist (about 70 hours)

- [ ] Milestone 1 check: run `t01-edit-constant` through Harbor with each agent; decide whether Harbor is the runner ([ADR 0010](docs/adr/0010-evaluate-harbor-as-runner.md)).
- [ ] Headless adapter for Claude Code (`claude -p --bare`, Anthropic Messages API, permission mode set).
- [ ] Headless adapter for OpenCode (`opencode run`, Chat Completions).
- [ ] Headless adapter for Codex (`codex exec`, Responses API). Headless mode and local providers are documented; a real run against vLLM and llama.cpp is still needed. MCP tasks are marked not supported while openai/codex#26234 is open.
- [ ] 20 small tasks with one right answer each, in seven groups: edit a file, edit several files, run a command, call an MCP tool, start a sub-agent, handle a long context, chain several steps ([task-suite.md](docs/specs/task-suite.md)).
- [ ] One container per task run on an internal network ([ADR 0008](docs/adr/0008-container-sandbox-per-task-run.md)).
- [ ] Probes, each with a likely fix: API surfaces, structured tool calls, many tools, context limit, slots, reasoning output. Link to tool-eval-bench for deeper server tests instead of rebuilding them.
- [ ] Results stored in SQLite, with the API surface recorded per task outcome.
- [ ] A generated table page (heatmap).
- [ ] A first table: about 8 models, 2 or 3 quants, 2 servers (vLLM and llama.cpp), 3 agents.
- [ ] A `SKILL.md` so an agent can run the doctor on its own setup.
- [ ] README with the table at the top and a one-line install.
- [ ] Register `local-agent-doctor` on PyPI as a pending trusted publisher ([ADR 0009](docs/adr/0009-package-name-local-agent-doctor.md)).

Build the doctor first and treat the table as its output. A results table alone draws few stars; a tool that diagnoses and fixes draws more.

## Recipe weeks: how it gets seen

In the DGX Spark community, a repository that shows how to run one newly released model on two Sparks collects 170 to 1,500 stars. Timing matters to the day.

When a major open model is released, stop other work for a week and publish a verified recipe. Each recipe should hold:

- [ ] Pinned container images.
- [ ] A one-command launch for two Sparks, with a single-Spark fallback.
- [ ] A benchmark script and raw JSON results.
- [ ] A tool-call test with many tools.
- [ ] A determinism check.
- [ ] A 2-hour soak run with a temperature log.
- [ ] The doctor's pass or fail for each agent.
- [ ] A pull request adding it to the sparkrun recipe registry.

The leading recipe's own README says its speed figures are the best seen and not typical. Repeatable numbers are your difference.

## How many stars to expect

The two research passes disagreed.

- One put a results table alone at 150 to 600 stars, because every comparable benchmark sits under 450.
- The other put a tool that diagnoses and fixes at 1,000 to 4,000, by comparison with three tools between 2,600 and 3,700, and gave it a 25-30% chance of passing 1,000.

Both are estimates without a source. Since then, Harbor (8.2k) has shown a larger agent-evaluation audience exists, and the closest local-agent measurements have 0 to 51 stars. Neither changes the estimates on its own.

## Risks

- New models, server versions and agent versions arrive weekly, so the table needs constant re-runs.
- The owner community is small. No sales figure was found.
- One recipe author already has a following.
- Star counts in this niche may be inflated.
- Claude Code with non-Claude models is a configuration Anthropic does not support; a release can break it at any time.
- Codex depends on the Responses API and its MCP path is broken on local providers today.
- A larger project (Harbor) or tool-eval-bench could add per-action diagnosis first.

## Stop rule

If your first two recipes each stay under 100 stars, drop the recipes and keep only the doctor.

## Changes after research, 18 December 2026

Evidence for each change is in [docs/research/](docs/research/README.md).

| Change | Why | Evidence |
|---|---|---|
| "No repository scores real agents across models and quants" replaced by a narrower gap | spark-evals runs Codex through Harbor on DGX Spark across models and quants; DG1001/local-agentic-coding-128gb runs opencode and Claude Code on GB10; Harbor runs the three agents against any endpoint | https://github.com/DanTup/spark-evals, https://github.com/DG1001/local-agentic-coding-128gb, https://github.com/harbor-framework/harbor |
| Added a milestone 1 check of Harbor as the runner | Harbor already installs and drives the three agents in Docker with a custom base URL; this could save much of the runner work | https://github.com/harbor-framework/harbor/tree/main/src/harbor/agents/installed, [ADR 0010](docs/adr/0010-evaluate-harbor-as-runner.md) |
| Codex moved from "assumed" to "documented, run still needed", with the Responses API requirement | Chat Completions support was removed from Codex; `codex exec`, `--oss` and custom providers are documented | https://github.com/openai/codex/discussions/7782, https://learn.chatgpt.com/docs/non-interactive-mode |
| Codex MCP tasks marked not supported on local providers | MCP tools are not callable on non-OpenAI Responses providers | https://github.com/openai/codex/issues/26234 |
| API surface added to the table and the stored results | Claude Code, Codex and OpenCode each use a different endpoint family on the same server | https://code.claude.com/docs/en/llm-gateway-protocol, https://docs.vllm.ai/en/latest/serving/online_serving/ |
| First-table servers set to vLLM and llama.cpp | Both serve all three API surfaces natively, so no translation proxy is needed | https://docs.vllm.ai/en/latest/serving/online_serving/, https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md |
| Server checks cut to the probes diagnosis needs, with a link to tool-eval-bench | tool-eval-bench already ships a `doctor` for tool-call parsing and chat templates | https://github.com/SeraphimSerapis/tool-eval-bench |
| Task count fixed at 20 and a seventh group, "chain several steps", added | Multi-step corruption with speculative decoding and prefix caching is a documented failure that single-call tasks miss | https://github.com/NVIDIA/dgx-spark-playbooks/issues/89 |
| Container per task run added to the checklist | Claude Code's own docs say its Bash sandbox is not a security boundary; `claude -p` without `--bare` runs project hooks and MCP servers | https://code.claude.com/docs/en/sandboxing, https://code.claude.com/docs/en/headless, [ADR 0008](docs/adr/0008-container-sandbox-per-task-run.md) |
| Adapters must set a permission mode | `claude -p` denies tool calls that need approval by default, which would be scored as "prose, no edit" | https://code.claude.com/docs/en/headless |
| New failure categories: `api-incompatible`, `empty-response`, `unknown-tool` | Each is documented in open issues | https://github.com/openai/codex/issues/26234, https://github.com/eugr/spark-vllm-docker/issues/479, https://github.com/eugr/spark-vllm-docker/issues/463 |
| Package name proposed: `local-agent-doctor` | Free on PyPI and npm; no GitHub repository uses it | [launch-and-community.md](docs/research/launch-and-community.md#package-and-command-name), [ADR 0009](docs/adr/0009-package-name-local-agent-doctor.md) |
| "Why you" no longer claims it runs anywhere with pure Python | Container sandboxing adds a Docker requirement | [ADR 0008](docs/adr/0008-container-sandbox-per-task-run.md) |
| Server adapters from project 01 must cover two more API surfaces | Coding agents need Anthropic Messages and Responses, not only Chat Completions | [technical-servers-tool-calling.md](docs/research/technical-servers-tool-calling.md) |
| Three risks added: unsupported Claude Code configuration, Codex dependence on Responses, competitors adding diagnosis | As above | https://code.claude.com/docs/en/llm-gateway |
| Star-count note added | Harbor at 8,183 stars and local-agent measurements at 0 to 51 stars give new reference points | [competitors.md](docs/research/competitors.md) |

### If the gap closes

If Harbor, tool-eval-bench or another project ships per-action failure categories with server-setting fixes before launch, stop building a separate tool. Instead contribute the task suite and failure categories to that project as a dataset or module, keep the DGX Spark table as this repository's output, and keep the recipe weeks. [I]
