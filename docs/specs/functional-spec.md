# Functional spec

**Status: Draft, v0.1.** Planned tool name: `local-agent-doctor` ([ADR 0009](../adr/0009-package-name-local-agent-doctor.md), Proposed).

## Purpose

Tell a person who runs a coding agent against their own model server which agent actions fail, why, and which server setting most likely fixes it. Publish the same measurements as a reproducible table.

## Users

| User | Situation | What they need |
|---|---|---|
| Local-model user | Runs Claude Code, OpenCode or Codex against vLLM, llama.cpp or Ollama; the agent writes prose and never edits | A run under 30 minutes that names the failing action and a likely fix |
| DGX Spark owner | Picks a model and quant for two units | A table of which combinations work with which agent |
| Recipe author | Publishes a launch recipe for a new model | A pass or fail per agent to put in the recipe |
| Server or agent maintainer | Receives a bug report about tool calling | A small, repeatable reproducer with a result file |
| Contributor | Has hardware the maintainer lacks | A way to submit a row that others can reproduce |

## User stories

1. As a local-model user, I point the tool at my server address and the agents installed on my machine, and get a report listing each task as pass, fail, error or not supported.
2. As a local-model user, for each failed task I see one failure category and, when a probe explains it, a likely fix that names a setting.
3. As a local-model user, I can run only the probes, in seconds, before a full run.
4. As a DGX Spark owner, I read a public table of model, quant, server, API surface and agent with pass counts per action.
5. As a recipe author, I run the suite for one model and paste the per-agent summary into my recipe.
6. As a maintainer of an agent or server, I rerun one task with the same settings from a result file someone attached to an issue.
7. As a contributor, I export a result file with no keys, hostnames or personal paths and submit it through the issue form.
8. As an agent user, I ask my agent to run the diagnostics through a `SKILL.md`.

## Scope for v0.1

In scope:

- Agents: Claude Code, OpenCode and Codex ([ADR 0007](../adr/0007-agents-supported-in-v0-1.md)).
- Servers: vLLM and llama.cpp for the first table; Ollama supported if time allows. Any server that serves the API surface an agent needs can be tried, recorded as "untested server".
- The 20 tasks in [task-suite.md](task-suite.md).
- Probes that read what the server exposes: API surfaces, model list, context length, slots, chat template capabilities where available, and whether a plain tool request returns structured tool calls.
- One container per task run ([ADR 0008](../adr/0008-container-sandbox-per-task-run.md)), with an unsandboxed mode that marks results as such.
- SQLite store, result files, local HTML report and public table page.
- Repeats per task (default 3), reported as counts.
- A first table: about 8 models, 2 or 3 quants, 2 servers, 3 agents, on two DGX Spark machines.

## Non-goals

- Ranking models on general coding ability. Tasks are small on purpose.
- Repairing tool calls or proxying traffic. forge and others do that.
- Deep server testing (wire formats, KV cache, quant drift). tool-eval-bench does that; the report links to it.
- Starting, stopping or tuning model servers.
- Reading GPU or hardware state.
- Speed benchmarking.
- Testing agents through cloud models. A cloud reference row may be added later, but it is not part of v0.1.
- Agents without a headless mode.

## Assumptions to confirm in milestone 1

- Each agent completes `t01-edit-constant` against vLLM and llama.cpp on DGX Spark, with the permission settings in [adapters.md](adapters.md).
- Claude Code in bare mode accepts a placeholder key with a local base URL.
- Harbor can run the same task; if so, the runner becomes a thin layer over it ([ADR 0010](../adr/0010-evaluate-harbor-as-runner.md)).
- Agents start inside a container with only the model server reachable.

## Acceptance for v0.1.0

- A user with Docker, one agent and one server gets a report in under 30 minutes for one model (time limit per task recorded). [I]
- Every task has fixture tests for each outcome its checker can return ([TESTING.md](../TESTING.md)).
- Every failure category has at least one recorded transcript that produces it.
- The first table is generated from the store by the released tool.
