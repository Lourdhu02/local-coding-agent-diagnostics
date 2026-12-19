# Local Coding Agent Diagnostics

Run coding agents against your own model server on about 20 small fixed tasks, see which actions fail, and get the likely fix.

[![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)

> **Status: pre-release.** There is no code and no published package yet. Everything under "What v0.1 will do" and "Planned usage" is planned and may change. No results in this repository are measurements yet.

## The problem

People connect coding agents such as Claude Code, Codex and OpenCode to open models served on their own machines. The agent then fails in ways that are hard to diagnose: it writes prose and never edits a file, or its tool calls arrive malformed.

What we know so far, with the evidence marks used in [RESEARCH.md](RESEARCH.md) (`[V]` page opened, `[S]` search summary only, `[I]` inference). Sources are in [docs/research/](docs/research/README.md).

- Tool calling breaks per model, quant, server version and server flags. One DGX Spark playbook issue went from 0 of 5 with 46 tools to a cause in speculative decoding plus prefix caching. [V]
- NVIDIA's own troubleshooting page lists Claude Code producing prose without editing files. [V]
- Two quants of the same model at the same bit width, from different producers, behaved very differently in OpenCode. [V]
- Each agent reaches the server through a different API: Claude Code through Anthropic Messages, Codex through OpenAI Responses, OpenCode through Chat Completions. A failure can sit in that path, not in the model. [V]
- Some projects already measure real agents on local models, but as one-off write-ups or large benchmarks. None is a tool you run on your setup that names the failing action and a likely fix. [I] See [docs/research/competitors.md](docs/research/competitors.md).

## What v0.1 will do

Planned for the first version (see [ROADMAP.md](ROADMAP.md) and the draft specs in [docs/specs/](docs/specs/README.md)):

- Run Claude Code (`claude -p`), OpenCode (`opencode run`) and Codex (`codex exec`) headlessly against a local model server. Codex needs a server with the OpenAI Responses API and its MCP tools do not work on local providers yet ([ADR 0007](docs/adr/0007-agents-supported-in-v0-1.md), Proposed).
- Run 20 small tasks with one right answer each, in seven groups: edit a file, edit several files, run a command, call an MCP tool, start a sub-agent, handle a long context, and chain several steps ([task-suite.md](docs/specs/task-suite.md)).
- Run each task in its own container that can reach only the model server ([ADR 0008](docs/adr/0008-container-sandbox-per-task-run.md), Proposed).
- Probe the server for common causes of failure, each with a likely fix: API surfaces served, tool-call parsing, many tools, context limit, parallel slots and reasoning output. For deeper server tests, use [tool-eval-bench](https://github.com/SeraphimSerapis/tool-eval-bench).
- Store results in SQLite and generate a table page (heatmap) of model, quant, server, API surface and agent.
- Publish a first public table of about 8 models, 2 or 3 quants, 2 servers (vLLM and llama.cpp) and 3 agents, measured on the maintainer's two DGX Spark machines.
- Ship a `SKILL.md` so an agent can run the diagnostics on its own setup.

Claude Code with non-Claude models is a configuration Anthropic does not support. Results describe how it behaved on the date of the run.

The tool talks to the model server only through its address, so it should run anywhere Docker, the agent and the server run, not only on DGX Spark.

## Planned usage

Not available yet. The proposed package and command name is `local-agent-doctor` ([ADR 0009](docs/adr/0009-package-name-local-agent-doctor.md)); commands are specified in [docs/specs/cli.md](docs/specs/cli.md). The intended flow:

1. Install the package with one command from PyPI (planned: `uv tool install local-agent-doctor`).
2. Run the probes against your model server's address.
3. Run the task suite for the agents installed on your machine. Each task runs in a throwaway container and workspace.
4. Read the report: which actions failed, the failure category, and the likely fix for your server settings.
5. Optionally export your run and submit it to the public table.

## How to help now

There is no code to review yet, but these help shape v0.1:

- **Report a failure you have seen.** Agent, model, quant, server and their versions, and what went wrong. Open a [result submission](https://github.com/Lourdhu02/local-coding-agent-diagnostics/issues/new/choose) and choose "Manual observation".
- **Check headless mode.** Whether Codex (`codex exec`) completes a file edit against llama.cpp's or vLLM's `/v1/responses` endpoint is unconfirmed. A reproducible yes or no is valuable.
- **Propose a task.** A small task with exactly one right answer that exercises one agent action.
- **Review the method.** Read [docs/METHODOLOGY.md](docs/METHODOLOGY.md) and [docs/RESULTS.md](docs/RESULTS.md) and challenge anything that would make the table misleading.

See [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

## Documentation

| Document | What it covers |
|---|---|
| [PLAN.md](PLAN.md) | Scope, first-version checklist, risks and stop rule |
| [RESEARCH.md](RESEARCH.md) | Summary of evidence, competitors and open questions; full sources in [docs/research/](docs/research/README.md) |
| [ROADMAP.md](ROADMAP.md) | Milestones, recipe weeks and what is out of scope |
| [docs/](docs/README.md) | Architecture, methodology, results policy, specs, research, development, testing, releases, maintaining and decision records |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to propose and submit work |
| [SUPPORT.md](SUPPORT.md) | Where to ask questions |
| [SECURITY.md](SECURITY.md) | How to report a vulnerability |
| [GOVERNANCE.md](GOVERNANCE.md) | How decisions are made |
| [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) | Community standards and reporting |

## Citing

If you use this tool or its results table in published work, cite it using [CITATION.cff](CITATION.cff). GitHub shows a "Cite this repository" link for it.

## Licence

[MIT](LICENSE). Copyright 2026 Lourdhu02. This is an independent project maintained under the personal GitHub account [Lourdhu02](https://github.com/Lourdhu02) and is not affiliated with any employer, agent vendor or hardware vendor.
