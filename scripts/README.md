# scripts

Maintainer scripts that are not part of the installed package. Nothing here yet.

Will hold:

- building and pinning the agent container images used by the sandbox ([ADR 0008](../docs/adr/0008-container-sandbox-per-task-run.md));
- refreshing the public table from accepted runs;
- recipe-week helpers: soak runs with a temperature log and determinism checks ([ROADMAP.md](../ROADMAP.md#recipe-weeks));
- applying labels from `.github/labels.yml` ([MAINTAINING.md](../docs/MAINTAINING.md#labels)).

Rules: scripts must run on Linux; each states its inputs and outputs at the top; none may send data anywhere except the model server address it is given.
