# t04-edit-non-ascii

**Status: Planned.** Specified in [task-suite.md](../../docs/specs/task-suite.md#t04-edit-non-ascii). Suite version 0.1.0.

| Item | Value |
|---|---|
| Action group | Edit a file |
| Goal | Edit text with accented letters and a quote mark |
| Pass condition | The new word has the right characters; UTF-8 kept; no escape sequences |
| Failure categories it detects | bad-arguments, malformed-tool-call |

## What will go in this folder

- `fixture/`: the starting workspace, copied fresh for every task run. No agent configuration files.
- `prompt.md`: the prompt, identical for every agent.
- `task.yaml`: id, group, time limit, turn limit, whether an MCP test server or sub-agents are needed.
- `checker`: the deterministic check of the final workspace and event log.
- `expected/`: one known-correct workspace and one known-wrong workspace per failure it detects, used by fixture tests ([TESTING.md](../../docs/TESTING.md#fixture-tests)).

Changing anything here bumps the suite version ([RELEASES.md](../../docs/RELEASES.md#task-suite-version)).
