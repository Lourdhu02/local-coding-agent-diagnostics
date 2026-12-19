# Architecture decision records

Significant design and scope decisions are recorded here, one file per decision, so that the reason survives after the discussion is forgotten. The format is described in [ADR 0001](0001-record-architecture-decisions.md).

| ADR | Title | Status |
|---|---|---|
| [0001](0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](0002-measure-real-agents-headlessly.md) | Measure real agents through their headless modes | Accepted |
| [0003](0003-talk-only-to-model-server-address.md) | Talk to the model server only through its address | Accepted |
| [0004](0004-share-components-with-vlm-benchmark.md) | Share server adapters, result store and report with vlm-object-detection-benchmark | Accepted |
| [0005](0005-diagnostics-first-table-as-output.md) | Build the diagnostics tool first and treat the table as its output | Accepted |
| [0006](0006-python-tooling-and-release-pipeline.md) | Python tooling and release pipeline | Accepted |
| [0007](0007-agents-supported-in-v0-1.md) | Agents supported in v0.1 | Proposed |
| [0008](0008-container-sandbox-per-task-run.md) | One container per task run | Accepted |
| [0009](0009-package-name-local-agent-doctor.md) | Package and command name: local-agent-doctor | Accepted |
| [0010](0010-evaluate-harbor-as-runner.md) | Evaluate Harbor as the runner before writing one | Accepted |

## Writing a new ADR

1. Copy [0000-template.md](0000-template.md) to the next number with a short hyphenated title.
2. Set the status to Proposed and open a pull request with the `type/docs` label.
3. Leave it open for comment for at least 7 days unless the change is urgent.
4. On merge, set the status to Accepted or Rejected and add it to the table above.

Accepted ADRs are not edited for substance. To change a decision, write a new ADR and mark the old one "Superseded by ADR NNNN".
