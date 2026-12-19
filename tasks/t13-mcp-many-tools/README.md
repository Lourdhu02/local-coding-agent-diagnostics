# t13-mcp-many-tools

**Status: Planned.** Specified in [task-suite.md](../../docs/specs/task-suite.md#t13-mcp-many-tools). Suite version 0.1.0.

| Item | Value |
|---|---|
| Action group | Call an MCP tool |
| Goal | Pick the right tool out of 60 |
| Pass condition | The correct tool was called and its result written |
| Failure categories it detects | tool-call-as-text, malformed-tool-call, unknown-tool, context-exceeded |

## What will go in this folder

- `fixture/`: the starting workspace, copied fresh for every task run. No agent configuration files.
- `prompt.md`: the prompt, identical for every agent.
- `task.yaml`: id, group, time limit, turn limit, whether an MCP test server or sub-agents are needed.
- `checker`: the deterministic check of the final workspace and event log.
- `expected/`: one known-correct workspace and one known-wrong workspace per failure it detects, used by fixture tests ([TESTING.md](../../docs/TESTING.md#fixture-tests)).

Changing anything here bumps the suite version ([RELEASES.md](../../docs/RELEASES.md#task-suite-version)).
