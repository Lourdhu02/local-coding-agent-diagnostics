# cli

Implements [cli.md](../../../docs/specs/cli.md).

Will hold: the command entry point, one module per command (`probe`, `agents`, `tasks`, `run`, `report`, `export`, `import`, `table`), the exit code table, and terminal and JSON output formatting.

Rules:

- Exit codes and option names are public contract; changing them is a breaking change ([RELEASES.md](../../../docs/RELEASES.md#versioning)).
- No business logic here; commands call other modules.
- One module per command, named after the command.
