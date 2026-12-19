# src

Python source, laid out as a `src/` package so tests run against the installed package, not the working tree. Nothing here is code yet; each folder holds a README saying what will go there.

| Folder | Package |
|---|---|
| [local_agent_doctor/](local_agent_doctor/README.md) | The `local-agent-doctor` package (name Proposed in [ADR 0009](../docs/adr/0009-package-name-local-agent-doctor.md)) |

The module map is in [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md#modules-and-folders).

## Naming rules

- Package and module folders use lower case with underscores.
- One responsibility per module folder, matching a row of the module table in ARCHITECTURE.md.
- No module imports from `report` or `cli`; those sit at the edge.
- `pyproject.toml` and the first `.py` files arrive together in the pull request that starts milestone 1.
