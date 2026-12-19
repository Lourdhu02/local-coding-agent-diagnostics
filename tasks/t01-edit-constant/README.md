# t01-edit-constant

**Status: Planned.** Specified in [task-suite.md](../../docs/specs/task-suite.md#t01-edit-constant). Suite version 0.1.0.

| Item | Value |
|---|---|
| Action group | Edit a file |
| Goal | Change one value in one file |
| Pass condition | That line has the new value; every other line is unchanged |
| Failure categories it detects | prose-no-edit, tool-call-as-text, malformed-tool-call, wrong-result |

## What will go in this folder

- `fixture/`: the starting workspace, copied fresh for every task run. No agent configuration files.
- `prompt.md`: the prompt, identical for every agent.
- `task.yaml`: id, group, time limit, turn limit, whether an MCP test server or sub-agents are needed.
- `checker`: the deterministic check of the final workspace and event log.
- `expected/`: one known-correct workspace and one known-wrong workspace per failure it detects, used by fixture tests ([TESTING.md](../../docs/TESTING.md#fixture-tests)).

Changing anything here bumps the suite version ([RELEASES.md](../../docs/RELEASES.md#task-suite-version)).
