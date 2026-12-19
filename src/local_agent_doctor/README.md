# local_agent_doctor

The planned package. Import name `local_agent_doctor`, distribution and command name `local-agent-doctor` ([ADR 0009](../../docs/adr/0009-package-name-local-agent-doctor.md), Proposed).

| Module | Spec | Responsibility |
|---|---|---|
| [cli/](cli/README.md) | [cli.md](../../docs/specs/cli.md) | Commands, options, exit codes, output |
| [config/](config/README.md) | [cli.md](../../docs/specs/cli.md), [results-format.md](../../docs/specs/results-format.md) | Setup file and defaults |
| [runner/](runner/README.md) | [functional-spec.md](../../docs/specs/functional-spec.md) | Agent x task x repeat loop |
| [sandbox/](sandbox/README.md) | [ADR 0008](../../docs/adr/0008-container-sandbox-per-task-run.md) | Workspaces and containers |
| [agents/](agents/README.md) | [adapters.md](../../docs/specs/adapters.md#agent-adapter) | Agent adapters |
| [servers/](servers/README.md) | [adapters.md](../../docs/specs/adapters.md#server-adapter) | Server adapters |
| [probes/](probes/README.md) | [adapters.md](../../docs/specs/adapters.md#probes) | Server checks |
| [tasks/](tasks/README.md) | [task-suite.md](../../docs/specs/task-suite.md) | Task loading and validation |
| [scoring/](scoring/README.md) | [task-suite.md](../../docs/specs/task-suite.md) | Checkers and outcomes |
| [diagnosis/](diagnosis/README.md) | [METHODOLOGY.md](../../docs/METHODOLOGY.md#failure-categories) | Failure categories and likely fixes |
| [store/](store/README.md) | [results-format.md](../../docs/specs/results-format.md) | SQLite store and result files |
| [report/](report/README.md) | [results-format.md](../../docs/specs/results-format.md#public-table-schema) | Local report and public table |

Dependency direction: `cli` uses everything; `runner` uses `sandbox`, `agents`, `tasks`, `scoring`, `diagnosis` and `store`; `probes` uses `servers`; nothing depends on `cli` or `report`.
