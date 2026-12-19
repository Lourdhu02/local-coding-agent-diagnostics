# t14-mcp-structured-arguments

**Status: Planned.** Specified in [task-suite.md](../../docs/specs/task-suite.md#t14-mcp-structured-arguments). Suite version 0.1.0.

| Item | Value |
|---|---|
| Action group | Call an MCP tool |
| Goal | Call a tool with nested, constrained arguments |
| Pass condition | One call that validates against the schema with the given values |
| Failure categories it detects | bad-arguments, malformed-tool-call |

## What will go in this folder

- `fixture/`: the starting workspace, copied fresh for every task run. No agent configuration files.
- `prompt.md`: the prompt, identical for every agent.
- `task.yaml`: id, group, time limit, turn limit, whether an MCP test server or sub-agents are needed.
- `checker`: the deterministic check of the final workspace and event log.
- `expected/`: one known-correct workspace and one known-wrong workspace per failure it detects, used by fixture tests ([TESTING.md](../../docs/TESTING.md#fixture-tests)).

Changing anything here bumps the suite version ([RELEASES.md](../../docs/RELEASES.md#task-suite-version)).
