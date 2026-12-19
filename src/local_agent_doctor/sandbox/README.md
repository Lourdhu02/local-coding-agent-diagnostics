# sandbox

Implements [ADR 0008](../../../docs/adr/0008-container-sandbox-per-task-run.md) and the options in [technical-sandboxing.md](../../../docs/research/technical-sandboxing.md#proposed-approach).

Will hold: workspace creation from a task fixture, container start and stop from a pinned agent image, the internal network that reaches only the model server, and the `--sandbox none` mode with its warning.

Rules:

- Mount only the task workspace. Never mount the home folder, SSH keys or cloud credentials.
- Record the agent image digest with every run.
- A workspace escape is a security bug ([SECURITY.md](../../../SECURITY.md)).
