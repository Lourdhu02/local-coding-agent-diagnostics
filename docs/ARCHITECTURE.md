# Architecture

**Status: Implemented, not yet run against real tools or servers.** Every module below exists in `src/local_agent_doctor/` and is tested with generated data, fake processes and mocked HTTP. The design comes from [PLAN.md](../PLAN.md), updated after the research of 18 December 2026 ([docs/research/](research/README.md)). Behaviour is specified in [docs/specs/](specs/README.md). Decisions are in [adr/](adr/README.md); open questions are at the end.

## Constraints

- Python package installed from PyPI with one command; planned name `local-agent-doctor` ([ADR 0009](adr/0009-package-name-local-agent-doctor.md), Proposed).
- Reaches the model server only through its network address ([ADR 0003](adr/0003-talk-only-to-model-server-address.md)). No GPU libraries, no vendor SDKs.
- Drives real agents through their own headless commands ([ADR 0002](adr/0002-measure-real-agents-headlessly.md)): Claude Code, OpenCode and Codex in v0.1 ([ADR 0007](adr/0007-agents-supported-in-v0-1.md), Proposed).
- Runs each task run in its own container on an internal network that reaches only the model server ([ADR 0008](adr/0008-container-sandbox-per-task-run.md), Proposed). This adds a container runtime requirement.
- May use Harbor for running agents in containers, pending a check in milestone 1 ([ADR 0010](adr/0010-evaluate-harbor-as-runner.md), Proposed).
- Shares the result store and report generator with vlm-object-detection-benchmark ([ADR 0004](adr/0004-share-components-with-vlm-benchmark.md)).

## How a run flows

1. **cli** reads options and the setup file and opens the store.
2. **servers** identifies the server and lists which API surfaces answer: Chat Completions, Responses, Anthropic Messages.
3. **probes** sends small requests to the server and stores findings. If no selected agent's API surface is served, the run stops with exit code 3.
4. **tasks** loads the selected task definitions from the top-level `tasks/` folder.
5. **runner** loops over agent x task x repeat. For each, **sandbox** creates a fresh workspace from the fixture and a container on an internal network; the **agents** adapter writes fresh agent config, starts the agent headlessly and captures its event stream.
6. **scoring** runs the task's checker on the final workspace and the normalised event log, giving pass, fail, error or not supported.
7. **diagnosis** assigns one failure category to each fail and links it to a probe finding when one explains it, producing a likely fix.
8. **store** writes the run, outcomes, event logs and findings to SQLite.
9. **report** builds the local report or, for the maintainer, the public table page under `results/`.

## Modules and folders

| Module | Folder | Spec it implements | Responsibility |
|---|---|---|---|
| cli | [src/local_agent_doctor/cli/](../src/local_agent_doctor/cli/) | [cli.md](specs/cli.md) | Commands, options, exit codes, terminal and JSON output |
| config | [src/local_agent_doctor/config/](../src/local_agent_doctor/config/) | [cli.md](specs/cli.md), [results-format.md](specs/results-format.md) | Setup file, defaults, metadata completeness |
| runner | [src/local_agent_doctor/runner/](../src/local_agent_doctor/runner/) | [functional-spec.md](specs/functional-spec.md) | Loop over agents, tasks and repeats; limits; incomplete runs |
| sandbox | [src/local_agent_doctor/sandbox/](../src/local_agent_doctor/sandbox/) | [ADR 0008](adr/0008-container-sandbox-per-task-run.md) | Workspaces, containers, internal network, unsandboxed mode |
| agents | [src/local_agent_doctor/agents/](../src/local_agent_doctor/agents/) | [adapters.md](specs/adapters.md#agent-adapter) | One adapter per agent; event normalisation |
| servers | [src/local_agent_doctor/servers/](../src/local_agent_doctor/servers/) | [adapters.md](specs/adapters.md#server-adapter) | One adapter per server kind; identity, surfaces, metadata |
| probes | [src/local_agent_doctor/probes/](../src/local_agent_doctor/probes/) | [adapters.md](specs/adapters.md#probes) | Server checks and their findings |
| tasks | [src/local_agent_doctor/tasks/](../src/local_agent_doctor/tasks/) | [task-suite.md](specs/task-suite.md) | Load and validate task definitions; suite version |
| scoring | [src/local_agent_doctor/scoring/](../src/local_agent_doctor/scoring/) | [task-suite.md](specs/task-suite.md), [METHODOLOGY.md](METHODOLOGY.md#pass-and-fail) | Checkers and outcomes |
| diagnosis | [src/local_agent_doctor/diagnosis/](../src/local_agent_doctor/diagnosis/) | [METHODOLOGY.md](METHODOLOGY.md#failure-categories), [RESULTS.md](RESULTS.md#how-a-likely-fix-is-worded) | Failure categories and likely fixes |
| store | [src/local_agent_doctor/store/](../src/local_agent_doctor/store/) | [results-format.md](specs/results-format.md) | SQLite store, result file export and import |
| report | [src/local_agent_doctor/report/](../src/local_agent_doctor/report/) | [results-format.md](specs/results-format.md#public-table-schema), [RESULTS.md](RESULTS.md) | Local report and public table page |

Other top-level folders:

| Folder | Holds |
|---|---|
| [tasks/](../tasks/README.md) | One folder per task: fixture, prompt, checker, fixture tests |
| [tests/](../tests/README.md) | Unit, integration, fixture and golden-file tests |
| [results/](../results/README.md) | Published result files and generated table data |
| [examples/](../examples/README.md) | Example setup files and sample reports |
| [scripts/](../scripts/README.md) | Maintainer scripts: image builds, table refresh, recipe-week helpers |
| [skill/](../skill/README.md) | The planned `SKILL.md` that lets an agent run the tool |

## API surfaces

Each agent reaches the server through a different endpoint family ([technical-agents-headless.md](research/technical-agents-headless.md)):

| Agent | Surface | vLLM | llama.cpp | Ollama |
|---|---|---|---|---|
| Claude Code | Anthropic Messages | yes | yes | subset |
| Codex | OpenAI Responses | yes | yes, Codex compatibility unconfirmed | yes, non-stateful |
| OpenCode | OpenAI Chat Completions | yes | yes | yes |

Sources: [technical-servers-tool-calling.md](research/technical-servers-tool-calling.md). The surface is stored with every task outcome and is a column in the table, because a failure can sit in a server's conversion layer rather than in the model.

## Implementation notes

- **Adapters by API surface.** Each tool adapter declares its surface and capabilities: MCP support, sub-agent support, turn limit. Tasks a tool cannot do are recorded as `not-supported` without starting it. Adapters build the command line, environment and config files for one task run and turn the tool's JSON event stream into the normalised event log in [adapters.md](specs/adapters.md#agent-adapter).
- **Sandbox protocol.** The runner talks to a `Sandbox` with `open`, `view`, `run_agent`, `run_python` and `close`. `ContainerSandbox` builds Docker or Podman command lines; `HostSandbox` is `--sandbox none`. A Harbor-backed sandbox could implement the same protocol if [ADR 0010](adr/0010-evaluate-harbor-as-runner.md) is accepted.
- **Container network.** Each run creates an internal network and a small relay container joined to it under the alias `model-server`, which forwards to the real server address (through `host.docker.internal` when the server is on the host). Task containers join only that network. They run with all capabilities dropped, `no-new-privileges` and a process limit.
- **What is mounted.** The task workspace, a per-run folder for the tool's config and logs, and the read-only shared assets with the test MCP server. Check scripts run in a second container with `--network none`.
- **Keys.** Passed to the container with `-e NAME`, so the value never appears on a command line, and never written to the store.
- **Checks.** Each task's `task.yaml` lists declarative checks from a fixed registry. Every task has known-correct and known-wrong final workspaces under `tasks/<task>/expected/`, replayed through the checks in the test suite.
- **Classification.** Failure categories are tried in the order in [METHODOLOGY.md](METHODOLOGY.md#failure-categories); the first that matches the event log and checker evidence wins.
- **Store.** SQLite with a schema version and a migration table, plus one JSON Lines event log per task run in a folder next to the database. Result files are zip archives with a manifest of what was removed.

## Security boundaries

- The container is the boundary, not the agent's own sandbox ([technical-sandboxing.md](research/technical-sandboxing.md)).
- Fixtures carry no agent configuration; adapters write it fresh ([task-suite.md](specs/task-suite.md#rules-for-every-task)).
- Keys are read from the environment, passed only into the container, and never stored ([SECURITY.md](../SECURITY.md)).
- The report escapes all model output.

## Open questions

- Does Harbor fit as the runner? ([ADR 0010](adr/0010-evaluate-harbor-as-runner.md), milestone 1.)
- Does Claude Code in bare mode accept a placeholder key with a local base URL? (Milestone 1.)
- Does Codex complete a task against llama.cpp's Responses endpoint? (Milestone 1.)
- How are components shared with vlm-object-detection-benchmark: a shared package, or copied code with a note of origin? ([ADR 0004](adr/0004-share-components-with-vlm-benchmark.md).)
- How many repeats per task are needed for stable results? ([METHODOLOGY.md](METHODOLOGY.md#repeats-and-variance).)
