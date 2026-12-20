# Roadmap

This roadmap turns [PLAN.md](PLAN.md) into milestones. Week numbers are plan weeks from PLAN.md, not calendar dates. Nothing here is a promise; the plan may change as evidence comes in, and changes of scope are recorded as decision records in [docs/adr/](docs/adr/README.md).

Budget: about 70 hours for the first version, built in weeks 17-28, launched in week 29.

## Milestone 0: repository ready

- [x] Plan and research notes.
- [x] Contribution, security, support and governance documents.
- [x] Proposed architecture, methodology and results policy.
- [x] Research checked again on 18 December 2026 ([docs/research/](docs/research/README.md)).
- [x] Draft v0.1 specs ([docs/specs/](docs/specs/README.md)) and the folder skeleton, with no code.
- [ ] Repository published on GitHub, labels applied from `.github/labels.yml`, private vulnerability reporting and Discussions turned on.

## Milestone 1: headless agents against a local endpoint

This comes first because every later step depends on it. Agent facts are in [docs/research/technical-agents-headless.md](docs/research/technical-agents-headless.md).

- [ ] Run `t01-edit-constant` through Harbor with each agent against vLLM or llama.cpp on DGX Spark, and decide whether Harbor is the runner ([ADR 0010](docs/adr/0010-evaluate-harbor-as-runner.md)).
- [ ] Claude Code runs headlessly (`claude -p --bare`, Anthropic Messages API, permission mode set) against a local model server and edits a file. Confirm a placeholder key works in bare mode.
- [ ] OpenCode runs headlessly (`opencode run --standalone`) against a local model server and edits a file.
- [ ] Codex runs headlessly (`codex exec`, Responses API) against vLLM and llama.cpp and edits a file. Its headless mode and local providers are documented; the run is still needed. If it fails, record why and ship v0.1 with two agents.
- [ ] Each agent starts inside a container that reaches only the model server ([ADR 0008](docs/adr/0008-container-sandbox-per-task-run.md)).
- [ ] Register `local-agent-doctor` on PyPI as a pending trusted publisher ([ADR 0009](docs/adr/0009-package-name-local-agent-doctor.md)).

## Milestone 2: task suite and runner

- [x] The 20 tasks in [docs/specs/task-suite.md](docs/specs/task-suite.md), in seven groups: edit a file, edit several files, run a command, call an MCP tool, start a sub-agent, handle a long context, chain several steps.
- [ ] Each task runs in a fresh container and workspace and is checked by a deterministic checker. The code and checkers exist; a real container run is still needed.
- [x] Failures are sorted into the categories in [docs/METHODOLOGY.md](docs/METHODOLOGY.md#failure-categories).

## Milestone 3: probes

Specified in [docs/specs/adapters.md](docs/specs/adapters.md#probes). Deeper server testing is left to tool-eval-bench.

- [x] API surfaces served, with a suggested fix.
- [x] Structured tool calls on each surface, and with many tools, with a suggested fix.
- [x] Context limit, with a suggested fix.
- [x] Parallel slots, with a suggested fix.
- [x] Reasoning output (empty replies), with a suggested fix.

## Milestone 4: results and report

- [ ] Results stored in SQLite in the format in [docs/specs/results-format.md](docs/specs/results-format.md), with the API surface per task outcome, reusing the result store from the sibling vlm-object-detection-benchmark project ([ADR 0004](docs/adr/0004-share-components-with-vlm-benchmark.md)). The store is written in this repository; sharing it is still open.
- [x] A generated table page (heatmap).

## Milestone 5: v0.1.0 (launch, week 29)

- [ ] A first table: about 8 models, 2 or 3 quants, 2 servers (vLLM and llama.cpp), 3 agents (2 if Codex is ruled out).
- [ ] A `SKILL.md` so an agent can run the diagnostics on its own setup.
- [ ] README with the table at the top and a one-line install.
- [ ] First release published to PyPI following [docs/RELEASES.md](docs/RELEASES.md).

## Recipe weeks

Up to four weeks of about 8 hours each, any time from week 9. When a major open model is released, other work stops for a week to publish a verified recipe for running it on two DGX Spark machines. Each recipe holds:

- [ ] Pinned container images.
- [ ] A one-command launch for two Sparks, with a single-Spark fallback.
- [ ] A benchmark script and raw JSON results.
- [ ] A tool-call test with many tools.
- [ ] A determinism check.
- [ ] A 2-hour soak run with a temperature log.
- [ ] The diagnostics' pass or fail for each agent.
- [ ] A pull request adding it to the sparkrun recipe registry.

**Stop rule:** if the first two recipes each stay under 100 stars, drop the recipes and keep only the diagnostics tool.

## Out of scope

These were considered and rejected in [RESEARCH.md](RESEARCH.md) and [docs/research/competitors.md](docs/research/competitors.md) because other projects already cover them, or because users have shown they do not want them:

- A cross-hardware speed leaderboard.
- A "which model fits my machine" tool.
- A launcher or cluster wizard for DGX Spark.
- A hardware dashboard or hardware doctor.
- A router or proxy in front of the model server.
- A tool that repairs tool calls in transit. This project measures and diagnoses; it does not patch traffic.
- A configuration autotuner.
- A local "offload" delegate for cloud agents.
- Tests that use mock tools in place of real agents.
- A deep server doctor. tool-eval-bench already provides one; this project keeps only the probes its diagnosis needs.

Requests in these areas will be closed with a pointer to this list unless new evidence changes the decision.
