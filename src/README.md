# src

Python source in a `src/` layout, so tests run against the installed package rather than the working tree.

| Folder | Package |
|---|---|
| [local_agent_doctor/](local_agent_doctor/) | The `local-agent-doctor` package ([ADR 0009](../docs/adr/0009-package-name-local-agent-doctor.md)) |

The module map is in [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md#modules-and-folders).

## Naming rules

- Package and module folders use lower case with underscores.
- One responsibility per module folder, matching a row of the module table in ARCHITECTURE.md.
- No module imports from `report` or `cli`; those sit at the edge.
